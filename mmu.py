import json
from collections import OrderedDict

def load_config(path):
    with open(path) as f:
        c = json.load(f)
    c['num_frames'] = c['ram_size'] // c['page_size']
    c['offset_bits'] = c['page_size'].bit_length() - 1
    return c

class TLB:
    def __init__(self, size):
        self.size = size
        self.entries = OrderedDict()  # vpn -> frame

    def lookup(self, vpn):
        if vpn in self.entries:
            self.entries.move_to_end(vpn)
            return self.entries[vpn]
        return None

    def insert(self, vpn, frame):
        if vpn in self.entries:
            self.entries.move_to_end(vpn)
        else:
            if len(self.entries) >= self.size:
                self.entries.popitem(last=False)
            self.entries[vpn] = frame

    def invalidate(self, vpn):
        if vpn in self.entries:
            del self.entries[vpn]

class PageTable:
    def __init__(self):
        self.entries = {}  # vpn -> [valid, dirty, frame]

    def lookup(self, vpn):
        return self.entries.get(vpn, None)

    def set(self, vpn, frame, dirty=False):
        self.entries[vpn] = [True, dirty, frame]

    def invalidate(self, vpn):
        if vpn in self.entries:
            self.entries[vpn][0] = False

    def set_dirty(self, vpn):
        if vpn in self.entries:
            self.entries[vpn][1] = True

class MMU:
    def __init__(self, config):
        self.cfg = config
        self.tlb = TLB(config['tlb_size'])
        self.pt = PageTable()
        self.free_frames = list(range(config['num_frames']))
        self.frame_to_vpn = {}
        self.fifo_queue = []
        self.lru_map = OrderedDict()
        # Stats
        self.tlb_hits = 0
        self.tlb_misses = 0
        self.page_faults = 0
        self.disk_writes = 0
        self.total_time_ns = 0
        self.total_refs = 0

    def translate(self, addr, op, algorithm='LRU'):
        cfg = self.cfg
        vpn = addr >> cfg['offset_bits']
        self.total_refs += 1
        time_ns = 0

        # TLB Lookup
        frame = self.tlb.lookup(vpn)
        if frame is not None:
            self.tlb_hits += 1
            time_ns += cfg['latency_tlb_ns']
        else:
            self.tlb_misses += 1
            time_ns += cfg['latency_tlb_ns']  # TLB miss still costs 1ns
            pte = self.pt.lookup(vpn)

            if pte and pte[0]:  # Page Table Hit
                frame = pte[2]
                time_ns += cfg['latency_ram_ns']
                self.tlb.insert(vpn, frame)
            else:  # Page Fault
                self.page_faults += 1
                time_ns += cfg['latency_ram_ns']

                if self.free_frames:
                    frame = self.free_frames.pop(0)
                else:
                    frame, evicted_vpn = self._evict(algorithm)
                    # Dirty bit check
                    pte_evict = self.pt.lookup(evicted_vpn)
                    if pte_evict and pte_evict[1]:
                        self.disk_writes += 1
                        time_ns += cfg['latency_disk_ns']
                    self.pt.invalidate(evicted_vpn)
                    self.tlb.invalidate(evicted_vpn)

                self.pt.set(vpn, frame)
                self.frame_to_vpn[frame] = vpn
                self.tlb.insert(vpn, frame)
                time_ns += cfg['latency_disk_ns']  # Page in from disk

        # Dirty bit on write
        if op == 'W':
            self.pt.set_dirty(vpn)

        # LRU tracking
        if algorithm == 'LRU':
            if vpn in self.lru_map:
                self.lru_map.move_to_end(vpn)
            else:
                self.lru_map[vpn] = frame
        elif algorithm == 'FIFO':
            if vpn not in self.fifo_queue:
                self.fifo_queue.append(vpn)

        self.total_time_ns += time_ns
        return frame, time_ns

    def _evict(self, algorithm):
        if algorithm == 'LRU':
            evicted_vpn, _ = self.lru_map.popitem(last=False)
        else:  # FIFO
            evicted_vpn = self.fifo_queue.pop(0)
        frame = self.pt.lookup(evicted_vpn)[2]
        return frame, evicted_vpn

    def stats(self):
        total = self.total_refs
        hit_rate = self.tlb_hits / total * 100 if total else 0
        fault_rate = self.page_faults / total * 100 if total else 0
        eat = self.total_time_ns / total if total else 0
        print(f"\n{'='*45}")
        print(f"  PERFORMANCE REPORT")
        print(f"{'='*45}")
        print(f"  Total References : {total}")
        print(f"  TLB Hits         : {self.tlb_hits} ({hit_rate:.2f}%)")
        print(f"  TLB Misses       : {self.tlb_misses}")
        print(f"  Page Faults      : {self.page_faults} ({fault_rate:.2f}%)")
        print(f"  Disk Writes      : {self.disk_writes}")
        print(f"  Total Time (ns)  : {self.total_time_ns:,}")
        print(f"  EAT (ns)         : {eat:.2f}")
        print(f"{'='*45}\n")
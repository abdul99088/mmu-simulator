import json
from mmu import load_config, MMU

def simulate_fifo_on_list(trace, num_frames):
    memory = []
    faults = 0
    for page in trace:
        if page not in memory:
            faults += 1
            if len(memory) >= num_frames:
                memory.pop(0)
            memory.append(page)
    return faults

def prove_belady():
    trace = [1,2,3,4,1,5,6,1,2,3,4,5]
    print("\n=== BELADY'S ANOMALY PROOF ===")
    print(f"Trace: {trace}")
    print(f"{'Frames':<10} {'Faults':<10} {'Anomaly?'}")
    print("-" * 35)
    prev = None
    for frames in [3, 4]:
        faults = simulate_fifo_on_list(trace, frames)
        if prev is not None and faults > prev:
            flag = "✅ ANOMALY CONFIRMED"
        else:
            flag = ""
        print(f"{frames:<10} {faults:<10} {flag}")
        prev = faults

def build_future(trace_file):
    future = {}
    accesses = []
    with open(trace_file) as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) != 2:
                continue
            addr = int(parts[0], 16)
            vpn = addr >> 12
            accesses.append((vpn, parts[1]))
    for i, (vpn, _) in enumerate(accesses):
        if vpn not in future:
            future[vpn] = []
        future[vpn].append(i)
    return accesses, future

def run_opt(cfg, accesses, future_use):
    import sys
    mmu = MMU(cfg)
    free = list(range(cfg['num_frames']))
    loaded_vpns = set()
    use_ptr = {vpn: 0 for vpn in future_use}

    for i, (vpn, op) in enumerate(accesses):
        mmu.total_refs += 1

        # advance pointer past current index
        while (use_ptr.get(vpn, 0) < len(future_use.get(vpn, [])) and
               future_use[vpn][use_ptr[vpn]] <= i):
            use_ptr[vpn] += 1

        frame = mmu.tlb.lookup(vpn)
        if frame is not None:
            mmu.tlb_hits += 1
            mmu.total_time_ns += cfg['latency_tlb_ns']
        else:
            mmu.tlb_misses += 1
            mmu.total_time_ns += cfg['latency_tlb_ns']
            pte = mmu.pt.lookup(vpn)

            if pte and pte[0]:
                frame = pte[2]
                mmu.total_time_ns += cfg['latency_ram_ns']
                mmu.tlb.insert(vpn, frame)
            else:
                mmu.page_faults += 1
                mmu.total_time_ns += cfg['latency_ram_ns'] + cfg['latency_disk_ns']

                if free:
                    frame = free.pop(0)
                else:
                    # OPT: evict page with furthest next use
                    worst_vpn = None
                    worst_time = -1
                    for fvpn, entry in mmu.pt.entries.items():
                        if not entry[0]:
                            continue
                        idx = use_ptr.get(fvpn, 0)
                        uses = future_use.get(fvpn, [])
                        next_use = uses[idx] if idx < len(uses) else sys.maxsize
                        if next_use > worst_time:
                            worst_time = next_use
                            worst_vpn = fvpn

                    pte_e = mmu.pt.lookup(worst_vpn)
                    if pte_e and pte_e[1]:  # dirty bit
                        mmu.disk_writes += 1
                        mmu.total_time_ns += cfg['latency_disk_ns']
                    frame = pte_e[2]
                    mmu.pt.invalidate(worst_vpn)
                    mmu.tlb.invalidate(worst_vpn)
                    loaded_vpns.discard(worst_vpn)

                mmu.pt.set(vpn, frame)
                mmu.tlb.insert(vpn, frame)
                loaded_vpns.add(vpn)

        if op == 'W':
            mmu.pt.set_dirty(vpn)

    return mmu

def run(algorithm='LRU', num_frames=None):
    cfg = load_config('config.json')
    if num_frames:
        cfg['num_frames'] = num_frames

    if algorithm == 'OPT':
        accesses, future_use = build_future('trace.txt')
        mmu = run_opt(cfg, accesses, future_use)
    else:
        mmu = MMU(cfg)
        with open('trace.txt') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) != 2:
                    continue
                addr = int(parts[0], 16)
                op = parts[1]
                if addr > 0xFFFFFFFF:
                    continue
                mmu.translate(addr, op, algorithm)

    return mmu

def beladys_anomaly():
    print("\n=== BELADY'S ANOMALY (FIFO - Large Trace) ===")
    print(f"{'Frames':<10} {'Faults':<12} {'EAT(ns)':<18} {'Note'}")
    print("-" * 55)
    prev_faults = None
    for frames in [8, 16, 32, 64, 128]:
        mmu = run('FIFO', num_frames=frames)
        note = ""
        if prev_faults is not None and mmu.page_faults > prev_faults:
            note = "*** ANOMALY"
        print(f"{frames:<10} {mmu.page_faults:<12} {mmu.total_time_ns/mmu.total_refs:<18.2f} {note}")
        prev_faults = mmu.page_faults

# ── Main ──────────────────────────────────────────────
print("=" * 50)
print("  HIGH-PERFORMANCE VIRTUAL MEMORY & TLB SIMULATOR")
print("=" * 50)

for algo in ['FIFO', 'LRU', 'OPT']:
    print(f"\n=== {algo} ===")
    mmu = run(algo)
    mmu.stats()

beladys_anomaly()
prove_belady()

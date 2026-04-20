from mmu import load_config, MMU

cfg = load_config('config.json')
cfg['num_frames'] = 4

instructions = [
    (0x00001ABC, 'R'),
    (0x00002DEF, 'R'),
    (0x00003111, 'W'),
    (0x00001BCD, 'R'),
    (0x00004222, 'R'),
    (0x00005333, 'R'),
    (0x00002EEE, 'R'),
    (0x00003222, 'W'),
    (0x00006444, 'W'),
    (0x00001ABC, 'R'),
]

T = cfg['latency_tlb_ns']
R = cfg['latency_ram_ns']
D = cfg['latency_disk_ns']

def theoretical_cost(event, dirty_evict=False):
    base = {
        'TLB HIT':   T,
        'PT HIT':    T + R,
        'PAGE FAULT': T + R + D,
    }
    cost = base[event]
    if dirty_evict:
        cost += D
    return cost

mmu = MMU(cfg)
print(f"\nConfig: Page={cfg['page_size']}B | Frames=4 | TLB={cfg['tlb_size']}")
print(f"Latencies: TLB={T}ns | RAM={R}ns | DISK={D}ns")
print(f"\n{'#':<3} {'Addr':<12} {'Op':<3} {'VPN':<6} {'Offset':<8} {'Fr':<3} {'Event':<26} {'Theory(ns)':<13} {'Sim(ns)':<13} {'OK'}")
print("-" * 100)

total_theory = 0
total_sim = 0
all_match = True

for i, (addr, op) in enumerate(instructions):
    vpn = addr >> cfg['offset_bits']
    offset = addr & (cfg['page_size'] - 1)

    f_before = mmu.page_faults
    h_before = mmu.tlb_hits
    w_before = mmu.disk_writes

    frame, sim_ns = mmu.translate(addr, op, 'FIFO')

    tlb_hit = mmu.tlb_hits > h_before
    fault   = mmu.page_faults > f_before
    dwrite  = mmu.disk_writes > w_before

    if tlb_hit:
        event = 'TLB HIT'
    elif fault:
        event = 'PAGE FAULT'
    else:
        event = 'PT HIT'

    theory_ns = theoretical_cost(event, dirty_evict=dwrite)
    match = "✅" if theory_ns == sim_ns else "❌"
    if theory_ns != sim_ns:
        all_match = False

    total_theory += theory_ns
    total_sim    += sim_ns

    label = event + (" +DIRTY" if dwrite else "")
    print(f"{i+1:<3} {hex(addr):<12} {op:<3} {hex(vpn):<6} {hex(offset):<8} {frame:<3} {label:<26} {theory_ns:<13,} {sim_ns:<13,} {match}")

print("-" * 100)
print(f"\n{'TOTALS':<57} {total_theory:<13,} {total_sim:<13,} {'✅ ALL MATCH' if all_match else '❌ MISMATCH'}")
print(f"\nTheoretical EAT = {total_theory}/10 = {total_theory/10:,.1f} ns")
print(f"Simulated   EAT = {total_sim}/10    = {total_sim/10:,.1f} ns")
print(f"Difference      = {abs(total_theory - total_sim)} ns")

print(f"""
LATENCY MODEL PROOF:
  TLB Hit   = {T} ns
  PT Hit    = {T} + {R} = {T+R} ns
  Pg Fault  = {T} + {R} + {D} = {T+R+D:,} ns
  +DirtyWr  = +{D:,} ns
""")
import random

def generate_trace(filename, count=100000):
    # Small hot set of pages (like a real program)
    hot_pages = [random.randint(0, 500) for _ in range(20)]
    with open(filename, "w") as f:
        for _ in range(count):
            if random.random() < 0.85:  # 85% locality
                vpn = random.choice(hot_pages)
            else:
                vpn = random.randint(0, 0xFFFFF)
            offset = random.randint(0, 4095)
            addr = (vpn << 12) | offset
            op = random.choice(["R", "W"])
            f.write(f"0x{addr:08X} {op}\n")

generate_trace("trace.txt")
print("Trace generated!")
"""
simulate_crash.py
A safe, controllable script to simulate a real infrastructure failure for the PHOENIX demo.
This script intentionally consumes High CPU and/or Memory to trigger PHOENIX's
anomaly detection, prediction engine, and process-kill healing action.

Run this script in a separate terminal during your demo.
"""

import sys
import time
import multiprocessing
import threading

def burn_cpu():
    """Infinite loop to consume 100% of a single CPU core."""
    while True:
        _ = 2 ** 10000

def leak_memory(target_mb=500, chunk_mb=10, delay=0.5):
    """Gradually allocate memory to simulate a memory leak."""
    leaked_data = []
    total_allocated = 0
    
    print(f"[*] Starting memory leak... targeting {target_mb}MB")
    try:
        while total_allocated < target_mb:
            # Allocate a chunk of ~1MB strings
            chunk = "A" * (1024 * 1024 * chunk_mb)
            leaked_data.append(chunk)
            total_allocated += chunk_mb
            print(f"   -> Leaked {total_allocated}MB...")
            time.sleep(delay)
            
        print("[*] Memory leak target reached. Holding memory...")
        while True:
            time.sleep(1) # Just hold it
    except MemoryError:
        print("[!] Memory Error hit limit!")
    except KeyboardInterrupt:
        pass

def main():
    print("==================================================")
    print(">>> PHOENIX LIVE DEMO: CRASH SIMULATOR <<<")
    print("==================================================")
    print("This script will spawn greedy processes to trigger PHOENIX.")
    print("Choose a simulation mode:\n")
    print("  1. CPU Spike (Immediate High CPU)")
    print("  2. Memory Leak (Gradual RAM consumption)")
    print("  3. CPU + Memory Combo (Full System Stress)")
    print("\nPress Ctrl+C at any time to abort.")
    
    try:
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == '1':
            cores = max(1, multiprocessing.cpu_count() // 2)
            print(f"\n[!] Spawning {cores} CPU-burning processes...")
            print(">>> Waiting for PHOENIX to detect and kill this script. <<<")
            
            processes = []
            for _ in range(cores):
                p = multiprocessing.Process(target=burn_cpu)
                p.daemon = True
                p.start()
                processes.append(p)
                
            for p in processes:
                p.join()
                
        elif choice == '2':
            # Run memory leak in main thread so PHOENIX killing it frees the memory
            leak_memory()
            
        elif choice == '3':
            cores = max(1, multiprocessing.cpu_count() // 2)
            print(f"\n[!] Spawning {cores} CPU-burners + Memory Leak...")
            print(">>> Waiting for PHOENIX to detect and kill this script. <<<")
            
            for _ in range(cores):
                p = multiprocessing.Process(target=burn_cpu)
                p.daemon = True
                p.start()
                
            leak_memory(target_mb=1000)

        else:
            print("Invalid choice. Exiting.")
            
    except KeyboardInterrupt:
        print("\n\n[-] Simulation aborted by user.")
        sys.exit(0)

if __name__ == "__main__":
    # Ensure this script runs as 'python' so psutil can identify it easily
    # It will show up as a high-CPU python.exe process
    main()

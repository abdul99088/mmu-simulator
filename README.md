# 🧠 MMU Simulator

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A high‑fidelity simulation of a Memory Management Unit (MMU) for a paged virtual memory system, complete with a TLB, page table, and support for **FIFO**, **LRU**, and **OPT** page replacement algorithms.

This project demonstrates my understanding of low‑level operating system concepts by accurately modeling the performance impact of hardware components and proving **Belady's Anomaly**.

## 🎯 Problem Statement

In a modern operating system, the MMU translates virtual addresses to physical addresses. The performance of this process depends on:
- TLB hits vs. misses
- Page faults and the cost of disk I/O
- The efficiency of page replacement algorithms

**This simulator solves the problem of understanding these interactions** by modeling the timing and behavior of these components, allowing for analysis of their performance trade‑offs.

## ✨ Core Features

- **Complete MMU Pipeline**: Models TLB lookup → Page Table walk → Page fault handling.
- **3 Page Replacement Algorithms**:
  - **FIFO** (First-In-First-Out): Simple but subject to Belady's Anomaly.
  - **LRU** (Least Recently Used): Uses an ordered dictionary for O(1) access.
  - **OPT** (Optimal): Theoretical algorithm that evicts the page with the furthest next use.
- **Performance Accounting**:
  - Precise timing simulation (configurable latencies for TLB, RAM, disk)
  - Counts TLB hits/misses, page faults, disk writes, and total execution time
- **Belady's Anomaly Proof**: A built‑in demonstration that increasing the number of page frames can sometimes increase page faults.
- **Manual Trace Validation**: A demonstration that validates the simulator's timing calculations against theoretical models.

## 🛠️ Tech Stack

- **Language**: Python 3.8+
- **No external dependencies** – uses only the standard library
- **Configuration**: JSON for hardware parameters

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- No additional libraries required

### Installation

```bash
git clone https://github.com/abdul99088/mmu-simulator.git
cd mmu-simulator

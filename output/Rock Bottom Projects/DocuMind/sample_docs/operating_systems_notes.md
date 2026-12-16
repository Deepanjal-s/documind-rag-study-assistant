# Operating Systems — Unit Notes

## 1. Introduction to Operating Systems

An operating system (OS) is system software that acts as an intermediary between the user and the computer hardware. Its two main goals are convenience (making the computer easy to use) and efficiency (using hardware resources such as the CPU, memory and I/O devices well). Common examples are Linux, Windows, macOS and Android.

The kernel is the core part of the operating system that is always loaded in memory. It runs in kernel mode (privileged mode), where it can execute any instruction and access any memory address. User programs run in user mode and must request OS services through system calls, such as fork(), exec(), read(), write() and open(). This dual-mode operation protects the OS from faulty or malicious programs.

Types of operating systems include batch systems, multiprogramming systems, time-sharing (multitasking) systems, real-time operating systems (RTOS) and distributed systems. A real-time OS guarantees that tasks finish within strict time limits; hard real-time systems (for example airbag controllers) must never miss a deadline, while soft real-time systems (for example video streaming) can tolerate occasional delays.

## 2. Processes and Threads

A process is a program in execution. A program is a passive file on disk, while a process is active and has a program counter, registers, a stack, a heap, a data section and a text (code) section.

A process moves through five states: New, Ready, Running, Waiting (Blocked) and Terminated. The OS stores everything it knows about a process in a Process Control Block (PCB): process ID, state, program counter, CPU registers, scheduling information, memory-management information and the list of open files.

A context switch happens when the CPU switches from one process to another. The OS saves the state of the old process into its PCB and loads the saved state of the new process. Context switching is pure overhead because no useful work is done while switching.

A thread is the smallest unit of CPU execution inside a process. Threads of the same process share code, data and open files, but each thread has its own program counter, registers and stack. Threads are cheaper to create and switch than processes, which is why web servers and browsers use multithreading.

## 3. CPU Scheduling

The CPU scheduler selects which process in the ready queue gets the CPU next. Important scheduling criteria are CPU utilisation, throughput, turnaround time, waiting time and response time.

- Turnaround time = Completion time − Arrival time
- Waiting time = Turnaround time − Burst time
- Response time = Time of first run − Arrival time

First-Come, First-Served (FCFS) runs processes in order of arrival. It is simple and non-preemptive but suffers from the convoy effect, where short processes wait behind one long process.

Shortest Job First (SJF) runs the process with the smallest CPU burst first. It gives the minimum average waiting time, but the length of the next burst is hard to know in advance and long jobs may starve. The preemptive version is called Shortest Remaining Time First (SRTF).

Priority scheduling runs the highest-priority process first. Its main problem is starvation of low-priority processes, which is solved by aging — gradually increasing the priority of processes that wait for a long time.

Round Robin (RR) gives each process a fixed time slice called the time quantum (for example 10 ms) in circular order. If the quantum is very large, RR behaves like FCFS; if it is very small, too much time is wasted on context switches. Round Robin is designed for time-sharing systems and gives good response time.

Multilevel Queue scheduling divides the ready queue into separate queues (for example foreground interactive processes and background batch processes), each with its own algorithm. Multilevel Feedback Queue scheduling additionally allows processes to move between queues based on their behaviour.

## 4. Process Synchronisation

When several processes access shared data at the same time, the final result can depend on the order of execution. This situation is called a race condition. The part of a program that accesses shared data is called the critical section.

A correct solution to the critical-section problem must satisfy three requirements: mutual exclusion (only one process in the critical section at a time), progress (if no process is in the critical section, the selection of the next one cannot be postponed indefinitely) and bounded waiting (there is a limit on how many times others can enter before a waiting process gets its turn).

Peterson's solution is a classic software solution for two processes using a shared turn variable and a flag array. Hardware solutions use atomic instructions such as test-and-set and compare-and-swap.

A semaphore is an integer variable accessed only through two atomic operations: wait() (also called P or down) and signal() (also called V or up). A binary semaphore (mutex) takes only the values 0 and 1, while a counting semaphore can take any non-negative value and is used to control access to a pool of resources. Classic synchronisation problems include the Producer–Consumer (bounded buffer) problem, the Readers–Writers problem and the Dining Philosophers problem.

## 5. Deadlocks

A deadlock is a situation in which a set of processes are blocked forever because each process is holding a resource and waiting for a resource held by another process in the set.

A deadlock can occur only if all four Coffman conditions hold at the same time:
1. Mutual exclusion — at least one resource is non-shareable.
2. Hold and wait — a process holds at least one resource while waiting for others.
3. No preemption — resources cannot be forcibly taken away from a process.
4. Circular wait — there is a circular chain of processes, each waiting for a resource held by the next.

There are four ways of handling deadlocks: prevention (make sure at least one condition can never hold), avoidance (grant requests only if the system stays in a safe state), detection and recovery (allow deadlocks, detect them and then kill processes or preempt resources) and ignoring the problem (the Ostrich algorithm, used by most general-purpose operating systems).

The Banker's Algorithm, proposed by Edsger Dijkstra, is the best-known deadlock avoidance algorithm. Before granting a request it checks, using the Available, Max, Allocation and Need matrices, whether a safe sequence still exists in which every process can finish. Need = Max − Allocation. A Resource Allocation Graph (RAG) is used to visualise deadlocks; if every resource has a single instance, a cycle in the graph means a deadlock exists.

## 6. Memory Management

The memory-management unit (MMU) translates logical (virtual) addresses generated by the CPU into physical addresses in RAM.

Contiguous allocation gives every process one continuous block of memory. Placement strategies are First Fit, Best Fit and Worst Fit. Contiguous allocation suffers from external fragmentation — enough total free memory exists, but it is not in one continuous block. Compaction can reduce external fragmentation but is expensive.

Paging divides physical memory into fixed-size blocks called frames and logical memory into blocks of the same size called pages. A page table maps each page number to a frame number. Paging removes external fragmentation but can cause internal fragmentation in the last page of a process. A Translation Lookaside Buffer (TLB) is a small, fast cache of recent page-table entries that speeds up address translation.

Effective Access Time (EAT) with a TLB = h × (TLB time + memory time) + (1 − h) × (TLB time + 2 × memory time), where h is the TLB hit ratio.

Segmentation divides a program into logical units such as code, stack, heap and global data, each of variable size. It matches the programmer's view of memory but suffers from external fragmentation. Paging is invisible to the programmer, while segmentation is visible.

## 7. Virtual Memory

Virtual memory lets a process run even if it is not completely in physical memory, so programs can be larger than RAM. It is usually implemented with demand paging: a page is loaded into memory only when it is first needed.

A page fault occurs when a process accesses a page that is not currently in memory. The OS then finds the page on disk, finds a free frame (or replaces a page), loads the page, updates the page table and restarts the instruction.

Page replacement algorithms decide which page to remove when no frame is free:
- FIFO replaces the oldest page. It can suffer from Belady's anomaly, where adding more frames increases the number of page faults.
- Optimal (OPT) replaces the page that will not be used for the longest time in the future. It gives the lowest possible number of page faults but cannot be implemented in practice, so it is used as a benchmark.
- Least Recently Used (LRU) replaces the page that has not been used for the longest time. It is a good approximation of OPT and does not suffer from Belady's anomaly.

Thrashing happens when a process spends more time swapping pages in and out than executing, because it does not have enough frames for its working set. It can be controlled with the working-set model or page-fault frequency control.

## 8. File Systems and Disk Scheduling

A file system organises data on storage devices into files and directories. File allocation methods are contiguous allocation, linked allocation and indexed allocation (used by Unix inodes).

Disk scheduling algorithms reduce the seek time of the disk head:
- FCFS serves requests in order of arrival.
- SSTF (Shortest Seek Time First) serves the request closest to the current head position, but may starve far requests.
- SCAN (the elevator algorithm) moves the head in one direction serving requests until the end, then reverses.
- C-SCAN moves in one direction only and jumps back to the start, giving more uniform waiting time.
- LOOK and C-LOOK are like SCAN and C-SCAN but only go as far as the last request instead of the end of the disk.

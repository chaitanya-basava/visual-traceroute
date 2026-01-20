# Visual Traceroute Tool

A Python-based tool that performs a network traceroute using raw sockets, identifies the geographic location of each hop, and visualizes the path on an interactive map.

## ⚠️ Important: Root Privileges Required

**This tool uses Raw Sockets (`socket.SOCK_RAW`) to send and receive custom network packets.**
On macOS and Linux systems, creating raw sockets requires root/administrator privileges.

You must run this script using `sudo`:

```bash
sudo python3 traceroute.py google.com
```

## Features
- **Custom Traceroute Implementation**: Uses raw sockets instead of calling the system `traceroute`.
- **Geolocation**: Resolves IP addresses to physical locations (Latitude/Longitude).
- **Visualization**: Generates an interactive HTML map (`trace_map.html`) showing the packet's journey.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the tool:
   ```bash
   sudo python3 traceroute.py <target_domain>
   ```

## How It Works: The Networking Concepts

### 1. The Challenge of Infinite Loops & TTL
The Internet is a mesh of connected routers. Without a safeguard, a packet could circle endlessly between misconfigured routers, clogging the network. The **Internet Protocol (IP)** solves this with a field called **TTL (Time To Live)**. 
- TTL is a counter on every packet (e.g., starts at 64).
- Every router that handles the packet **decrements the TTL by 1**.
- If TTL reaches **0**, the router **discards** the packet and sends an error message back to the sender.

### 2. Hop-by-Hop Routing
Traceroute exploits the TTL mechanism to "discover" the path:
1. It sends the *first* packet with **TTL=1**.
   - The first router (your gateway) receives it, decrements TTL to 0, drops it, and replies. -> **We found Hop 1**.
2. It sends the *second* packet with **TTL=2**.
   - The first router decrements to 1 and forwards.
   - The second router decrements to 0, drops it, and replies. -> **We found Hop 2**.
3. It keeps increasing TTL until the packet actually reaches the destination.

### 3. ICMP Signaling
The error message routers send back is an **ICMP (Internet Control Message Protocol)** message.
- **Type 11 (Time Exceeded)**: Sent by intermediate routers when TTL hits 0.
- **Type 3 (Destination Unreachable)**: Sometimes sent if the port is closed (common in UDP traceroute).
- **Type 0 (Echo Reply)**: Sent by the final destination if we used an ICMP Echo Request (Ping) instead of UDP.

This tool listens for these specific ICMP signals to identify who is at each hop.

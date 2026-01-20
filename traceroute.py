import socket
import sys
import time
import requests
import folium
import os

# Configuration
MAX_HOPS = 64
TIMEOUT = 3.0  # Seconds
DEST_PORT = 33434  # Starting port for UDP traceroute

def get_location(ip):
    """
    Fetch location for an IP address using ip-api.com.
    """
    try:
        response = requests.get(f"http://ip-api.com/json/{ip}", timeout=3)
        if response.status_code == 200:
            data = response.json()
            if data['status'] == 'success':
                return {
                    'lat': data['lat'],
                    'lon': data['lon'],
                    'city': data['city'],
                    'country': data['country'],
                    'isp': data['isp'],
                    'ip': ip
                }
    except Exception as e:
        pass
    return None

def create_map(hops):
    """
    Create a folium map and plot the route.
    """
    locations = [h for h in hops if h['location'] is not None]
    
    if not locations:
        print("No geographic data found for any hops. Cannot generate map.")
        return

    start_loc = [locations[0]['location']['lat'], locations[0]['location']['lon']]
    m = folium.Map(location=start_loc, zoom_start=4)

    points = [[loc['location']['lat'], loc['location']['lon']] for loc in locations]
    if len(points) > 1:
        folium.PolyLine(points, color="blue", weight=2.5, opacity=1).add_to(m)
    for i, hop in enumerate(locations):
        loc = hop['location']
        popup_text = f"<b>Hop {hop['hop']}</b><br>IP: {loc['ip']}<br>{loc['city']}, {loc['country']}<br>{loc['isp']}"
        
        color = 'blue'
        if i == 0:
            color = 'green'
        elif i == len(locations) - 1:
            color = 'red'
            
        folium.Marker(
            location=[loc['lat'], loc['lon']],
            popup=popup_text,
            icon=folium.Icon(color=color, icon="info-sign")
        ).add_to(m)

    output_file = "trace_map.html"
    m.save(output_file)
    print(f"\nMap saved to {os.path.abspath(output_file)}")

def traceroute(dest_name):
    try:
        dest_addr = socket.gethostbyname(dest_name)
    except socket.gaierror:
        print(f"Error: Could not resolve {dest_name}")
        return

    print(f"Traceroute to {dest_name} ({dest_addr}), {MAX_HOPS} hops max, 52 byte packets")

    # ICMP socket to receive ICMP error messages
    try:
        recv_sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
    except PermissionError:
        print("Error: Root privileges required. Please run with sudo.")
        sys.exit(1)

    # UDP socket to send probes
    send_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)

    hops_data = []

    for ttl in range(1, MAX_HOPS + 1):
        # Set TTL for this packet
        send_sock.setsockopt(socket.SOL_IP, socket.IP_TTL, ttl)
        
        hop_rtts = []
        hop_addr = None
        
        # Send 3 probes per TTL
        for i in range(3):
            port = DEST_PORT + ttl
            
            # Send empty packet
            send_time = time.time()
            send_sock.sendto(b"", (dest_addr, port))
            
            curr_addr = None
            
            # Wait for response
            recv_sock.settimeout(TIMEOUT)
            try:
                _, addr = recv_sock.recvfrom(512)
                curr_addr = addr[0]
                recv_time = time.time()
                rtt = (recv_time - send_time) * 1000 # RTT in ms
                hop_rtts.append(f"{rtt:.3f} ms")
                
            except socket.timeout:
                hop_rtts.append("*")
                
            if curr_addr:
               hop_addr = curr_addr
        
        if hop_addr:
            try:
                host_name = socket.gethostbyaddr(hop_addr)[0]
            except socket.herror:
                host_name = hop_addr

            print(f"{ttl:>2}  {host_name} ({hop_addr})  {'  '.join(hop_rtts)}")
            
            # Fetch location for map (using the last successful IP for this hop)
            loc_data = get_location(hop_addr)
            hops_data.append({'hop': ttl, 'ip': hop_addr, 'location': loc_data})
            
            if hop_addr == dest_addr:
                break
        else:
            # No response for any probe
             print(f"{ttl:>2}  *  *  *")

    send_sock.close()
    recv_sock.close()
    
    create_map(hops_data)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: sudo python3 traceroute.py <hostname>")
        sys.exit(1)
        
    target = sys.argv[1]
    traceroute(target)

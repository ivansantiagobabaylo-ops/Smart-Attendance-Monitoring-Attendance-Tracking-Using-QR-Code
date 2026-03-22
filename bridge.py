import serial
import serial.tools.list_ports
import requests
import time


BAUD_RATE = 9600

SERVER_URL = "http://127.0.0.1:5000/rfid_scan" 

def find_arduino_port():
    """Automatically finds the COM port for an Arduino or Serial device."""
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        
        if 'Arduino' in p.description or 'USB Serial' in p.description:
            return p.device
    return None


target_port = find_arduino_port() or 'COM11' 

try:
    ser = serial.Serial(target_port, BAUD_RATE, timeout=1)
    print(f"✅ Connected to Arduino on {target_port}")
    print("--- System Ready. Waiting for RFID Scans... ---")
except Exception as e:
    print(f"❌ Connection Error: Could not open {target_port}.")
    print("Check if the Arduino is plugged in and the Serial Monitor is CLOSED.")
    exit()


while True:
    try:
        if ser.in_waiting > 0:
            
            raw_data = ser.readline().decode('utf-8', errors='ignore').strip()
            
            if raw_data:
                print(f"\n[SCAN] Detected ID: {raw_data}")
                
                
                try:
                    payload = {'uid': raw_data}
                    response = requests.post(SERVER_URL, json=payload, timeout=3)
                    
                    if response.status_code == 200:
                        res_json = response.json()
                        status = res_json.get('status', 'info')
                        msg = res_json.get('message', 'No message')
                        
                        
                        if status == 'success':
                            print(f"✨ SUCCESS: {msg}")
                        elif status == 'notice':
                            print(f"⚠️  NOTICE: {msg}")
                        else:
                            print(f"ℹ️  INFO: {msg}")
                    else:
                        print(f"❌ SERVER ERROR: Status {response.status_code}")
                        
                except requests.exceptions.ConnectionError:
                    print("❌ FAILED: Flask server is offline. Is app.py running?")
                except Exception as e:
                    print(f"❌ REQUEST ERROR: {e}")

    except serial.SerialException:
        print("\n❌ LOST CONNECTION: Arduino was unplugged!")
        break
    except KeyboardInterrupt:
        print("\nStopping bridge...")
        break
    
    time.sleep(0.1)
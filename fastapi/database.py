from influxdb_client import InfluxDBClient, Point

URL = "http://localhost:8086"
TOKEN = "-s4GUfOu7S9Udt4-6w3TabBuGFZbAMdT-vECqKqsBKnuKllLUm8DWRC8vUHMGse-6yn2BG3OMPOl8HaEM-K-RA=="
ORG = "chedly"
BUCKET = "chedly"

client = InfluxDBClient(url=URL, token=TOKEN, org=ORG)

write_api = client.write_api()
query_api = client.query_api()

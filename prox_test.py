from fp.fp import FreeProxy
import requests

# Get a free proxy (you can also filter by country_id=['US', 'SG'] etc)
proxy = FreeProxy(rand=True).get()
print(f"Testing proxy: {proxy}")

try:
    response = requests.get(
        "https://httpbin.org/ip", proxies={"http": proxy, "https": proxy}, timeout=10
    )
    print("Success:", response.json())
except Exception as e:
    print("Failed:", e)

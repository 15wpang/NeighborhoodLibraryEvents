
import requests

url = "https://deerfield.libnet.info/js/am-events-listings.js?v=1532"

response = requests.get(url, timeout=30)
js = response.text

keywords = [
    "eeventcaldata",
    "var options",
    "options =",
    "apiServer + '/v1/'",
]

for keyword in keywords:
    print("\n" + "=" * 60)
    print("SEARCH:", keyword)

    position = 0
    count = 0

    while True:
        position = js.find(keyword, position)

        if position == -1:
            break

        start = max(0, position - 1800)
        end = min(len(js), position + 3500)

        print(js[start:end])
        print("\n" + "-" * 60)

        position += len(keyword)
        count += 1

        if count >= 3:
            break

    if count == 0:
        print("No matches.")

print("\nDONE")

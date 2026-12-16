
import ipaddress
import json
import logging
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SOURCE_URL = "https://www.cloudflare.com/ips-v4/"
JSON_FILE = Path("list.json")
TXT_FILE = Path("list.txt")
TIMEOUT = 20

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

log = logging.getLogger("cloudflare")


def fetch_ipv4_ranges():
    """دریافت و اعتبارسنجی رنج‌های رسمی IPv4 کلادفلر."""

    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "Cloudflare-IPv4-Collector/1.0"},
    )

    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        content = response.read().decode("utf-8")

    networks = set()

    for line in content.splitlines():
        line = line.strip()

        if not line:
            continue

        try:
            network = ipaddress.ip_network(line, strict=True)

            if network.version != 4:
                log.warning("رکورد غیر IPv4 نادیده گرفته شد: %s", line)
                continue

            networks.add(str(network))

        except ValueError:
            log.warning("رکورد نامعتبر نادیده گرفته شد: %s", line)

    if not networks:
        raise RuntimeError("هیچ رنج IPv4 معتبری دریافت نشد.")

    return sorted(
        networks,
        key=lambda item: (
            int(ipaddress.ip_network(item).network_address),
            ipaddress.ip_network(item).prefixlen,
        ),
    )


def build_result(networks):
    now = datetime.now(timezone.utc)

    return {
        "last_update": now.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "last_timestamp": int(now.timestamp()),
        "source": SOURCE_URL,
        "total_ipv4_ranges": len(networks),
        "ipv4": networks,
    }


def write_outputs(result):
    JSON_FILE.write_text(
        json.dumps(result, indent=4, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    with TXT_FILE.open("w", encoding="utf-8") as file:
        file.write("Cloudflare Official IPv4 Ranges\n")
        file.write(f"Last Update: {result['last_update']}\n")
        file.write(f"Total IPv4 Ranges: {result['total_ipv4_ranges']}\n")
        file.write(f"Source: {result['source']}\n\n")

        for network in result["ipv4"]:
            file.write(network + "\n")


def main():
    log.info("شروع دریافت رنج‌های IPv4 کلادفلر...")

    networks = fetch_ipv4_ranges()
    result = build_result(networks)

    write_outputs(result)

    log.info(
        "پایان عملیات؛ تعداد %d رنج IPv4 ثبت شد.",
        len(networks),
    )


if __name__ == "__main__":
    main()

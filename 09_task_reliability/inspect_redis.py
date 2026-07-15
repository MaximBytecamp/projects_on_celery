import os
import time

from redis import Redis


def key_size(client, key, key_type):
    size_commands = {
        "hash": client.hlen,
        "list": client.llen,
        "set": client.scard,
        "stream": client.xlen,
        "zset": client.zcard,
    }
    command = size_commands.get(key_type)
    return command(key) if command else None


def main():
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    client = Redis.from_url(redis_url, decode_responses=True)
    client.ping()

    print(f"Redis broker: {redis_url}")
    keys = sorted(client.scan_iter(match="*"))

    if not keys:
        print("Broker is empty.")
        return

    for key in keys:
        key_type = client.type(key)
        size = key_size(client, key, key_type)
        suffix = f", items={size}" if size is not None else ""
        print(f"- {key}: type={key_type}{suffix}")

        if key.endswith("unacked_index"):
            now = time.time()
            for delivery_tag, timestamp in client.zrange(key, 0, -1, withscores=True):
                print(
                    f"    delivery_tag={delivery_tag}, "
                    f"unacked_for={max(0, now - timestamp):.1f}s"
                )


if __name__ == "__main__":
    main()

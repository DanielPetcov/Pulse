"""A fake HTTPS site: /fast answers after 100 ms, /dead never answers."""

import asyncio
import multiprocessing
import ssl

PROCESSES = 4  # one per CPU, so the fake site isn't the bottleneck

RESPONSE = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok"


async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        request = await reader.readuntil(b"\r\n\r\n")
        dead = request.startswith(b"GET /dead")
        await asyncio.sleep(30 if dead else 0.1)
        writer.write(RESPONSE)
        await writer.drain()
    except (ConnectionError, asyncio.IncompleteReadError, ssl.SSLError):
        pass
    finally:
        writer.close()


async def main() -> None:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain("/work/cert.pem", "/work/key.pem")
    server = await asyncio.start_server(
        handle, "0.0.0.0", 443, ssl=context, backlog=2048, reuse_port=True
    )
    async with server:
        await server.serve_forever()


def run() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    processes = [multiprocessing.Process(target=run) for _ in range(PROCESSES)]
    for process in processes:
        process.start()
    for process in processes:
        process.join()

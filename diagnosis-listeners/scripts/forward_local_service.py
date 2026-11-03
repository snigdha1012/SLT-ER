"""Keep a loopback endpoint stable while its verified model moves servers."""
import argparse
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--target-port', type=int, required=True)
    args = parser.parse_args()

    class Handler(BaseHTTPRequestHandler):
        def forward(self):
            connection = http.client.HTTPConnection('127.0.0.1', args.target_port, timeout=600)
            try:
                body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
                headers = {k:v for k,v in self.headers.items()
                           if k.lower() not in {'host', 'connection', 'transfer-encoding'}}
                connection.request(self.command, self.path, body=body, headers=headers)
                response = connection.getresponse()
                data = response.read()
                self.send_response(response.status)
                for key, value in response.getheaders():
                    if key.lower() not in {'content-length', 'transfer-encoding', 'connection'}:
                        self.send_header(key, value)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except (OSError, http.client.HTTPException) as exc:
                self.send_error(502, str(exc))
            finally:
                connection.close()

        do_GET = forward
        do_POST = forward

    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'Forwarding 127.0.0.1:{args.port} to 127.0.0.1:{args.target_port}', flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()

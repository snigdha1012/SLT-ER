"""CPU BGE embeddings in a separate process; no GPU or model environment changes."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from .store import write_json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-path', required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--port', type=int, default=8011)
    parser.add_argument('--record', type=Path, required=True)
    args = parser.parse_args()
    import torch
    from transformers import AutoModel, AutoTokenizer
    torch.set_num_threads(2)
    tokenizer = AutoTokenizer.from_pretrained(args.model_path, local_files_only=True)
    model = AutoModel.from_pretrained(args.model_path, local_files_only=True).to('cpu').eval()
    identity = dict(model='BAAI/bge-large-en-v1.5', revision=args.revision,
                    pooling='cls', normalize=True, max_length=512, query_prefix='', device='cpu')
    write_json(args.record, identity)

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            try:
                if self.path != '/embed':
                    self.send_error(404)
                    return
                length = int(self.headers.get('Content-Length', 0))
                if not 0 < length <= 100000:
                    raise ValueError('Invalid body length')
                text = json.loads(self.rfile.read(length))['text']
                encoded = tokenizer(text, return_tensors='pt', truncation=True, max_length=512)
                with torch.inference_mode():
                    vector = torch.nn.functional.normalize(model(**encoded).last_hidden_state[:, 0], p=2, dim=1)[0].tolist()
                payload = json.dumps(dict(vector=vector, embedding=identity)).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except Exception as error:
                self.send_error(400, str(error))

        def log_message(self, *args):
            pass

    HTTPServer(('127.0.0.1', args.port), Handler).serve_forever()


if __name__ == '__main__':
    main()

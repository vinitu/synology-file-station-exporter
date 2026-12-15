"""Expose Synology File Station share capacity as Prometheus metrics."""
import json
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from client import Client

LOG = logging.getLogger('synology-exporter')


def label(value):
    return str(value).replace('\\', '\\\\').replace('\n', '\\n').replace('"', '\\"')


def collect():
    start = time.monotonic()
    lines = ['# HELP synology_filestation_scrape_success Whether the DSM scrape succeeded.',
             '# TYPE synology_filestation_scrape_success gauge']
    samples = []
    try:
        shares = []
        with Client('FileStation') as client:
            offset = 0
            while True:
                data = client.call('SYNO.FileStation.List','list_share',2,
                                   {'offset':offset,'limit':100,'additional':json.dumps(['volume_status'])})
                batch = data.get('shares', [])
                shares.extend(batch)
                offset += len(batch)
                if not batch or offset >= int(data.get('total', offset)):
                    break
        samples.extend(['# HELP synology_filestation_shares Accessible shared folders.',
                        '# TYPE synology_filestation_shares gauge',
                        f'synology_filestation_shares {len(shares)}',
                        '# HELP synology_filestation_volume_total_bytes Volume size reported for a share.',
                        '# TYPE synology_filestation_volume_total_bytes gauge',
                        '# HELP synology_filestation_volume_free_bytes Volume free space reported for a share.',
                        '# TYPE synology_filestation_volume_free_bytes gauge',
                        '# HELP synology_filestation_volume_readonly Volume read-only status reported for a share.',
                        '# TYPE synology_filestation_volume_readonly gauge'])
        for share in shares:
            volume = share.get('additional', {}).get('volume_status') or {}
            name = label(share.get('name', ''))
            for field, metric in [('totalspace','total_bytes'), ('freespace','free_bytes'), ('readonly','readonly')]:
                val = volume.get(field)
                if isinstance(val, (bool, int, float)):
                    samples.append(f'synology_filestation_volume_{metric}{{share="{name}"}} {int(val)}')
        success = 1
    except Exception as exc:
        LOG.warning('DSM scrape failed: %s', type(exc).__name__)
        success = 0
    lines.append(f'synology_filestation_scrape_success {success}')
    lines.extend(samples)
    lines.extend(['# HELP synology_filestation_scrape_duration_seconds DSM scrape duration in seconds.',
                  '# TYPE synology_filestation_scrape_duration_seconds gauge',
                  f'synology_filestation_scrape_duration_seconds {time.monotonic() - start:.6f}'])
    return ('\n'.join(lines) + '\n').encode()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/healthz':
            body, status, content_type = b'ok\n', 200, 'text/plain'
        elif self.path == '/metrics':
            body, status, content_type = collect(), 200, 'text/plain; version=0.0.4; charset=utf-8'
        else:
            body, status, content_type = b'not found\n', 404, 'text/plain'
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    ThreadingHTTPServer(('0.0.0.0', int(os.getenv('PORT','9800'))), Handler).serve_forever()

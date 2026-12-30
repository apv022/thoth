import json
from pathlib import Path
import subprocess
import unittest

from nostr_sdk import EventBuilder, Keys, Kind, Tag
import demo_peers
import peer_catalog as peers


class Tests(unittest.TestCase):
    def test_trust(self):
        for origin in ['http://example.org','https://example.org/auth','https://user@example.org',
                       'https://127.0.0.1','http://127.0.0.1:9999','https://[::1]']:
            with self.assertRaises(ValueError):
                peers.descriptor(dict(name='Test',origin=origin))
        keys=Keys.generate()
        data=dict(name='Test',origin='https://catalog.example')
        event=EventBuilder(Kind(30078),json.dumps(data)).tags(
            [Tag.parse([tag,peers.TOPIC]) for tag in ('d','t')]).sign_with_keys(keys)
        key=keys.public_key().to_hex()
        self.assertEqual(peers.inspect_event(event.as_json(),key),data)
        with self.assertRaises(ValueError):
            peers.inspect_event(event.as_json(),'0'*64)
        with self.assertRaises(ValueError):
            peers.inspect_event(event.as_json().replace('Test','Other'),key)

    def test_demo(self):
        with demo_peers.demo() as (url,servers,root,app):
            subprocess.run(['node','test_peers.cjs',url],check=True,timeout=75)
            for server,queries in zip(servers,[['','atlas','botany'],['','atlas']]):
                self.assertEqual(server.hits,[])
                self.assertEqual([q for q,*_ in server.requests],queries*2)
                self.assertTrue(all(not ref and not cookies for _,_,ref,cookies in server.requests))
                print('initial request and response body bytes',server.requests[0][1],server.responses[0])
            self.assertFalse((root/'empty').exists())
            print('peer config bytes',(root/'peers.json').stat().st_size)
            info=Path(f'/proc/{app.pid}/status')
            if info.exists():
                print(next(line for line in info.read_text().splitlines() if line.startswith('VmHWM')))

"""Instrument checks without any external system or model."""
import tempfile, unittest
from pathlib import Path
from pilot import publisher, tick
from multiprocessing import get_context
C = get_context('spawn')
from score import outcome, read, write


class StoreBoundary(unittest.TestCase):

    def boundary(self, mode):
        with tempfile.TemporaryDirectory() as name:
            d = Path(name)
            main, worker = C.Pipe()
            out = C.SimpleQueue()
            lock = C.Lock()
            wake = C.Event()
            cancel = C.RawArray('b', 1)
            proc = C.Process(target=publisher, args=(0, d, worker, out, wake, lock, cancel), daemon=True)
            proc.start()
            self.assertEqual(out.get(), 'ok')
            main.send(4096)
            self.assertEqual(main.recv(), 'ready')
            v = tick()
            if mode == 'before':
                with lock:
                    cancel[0] = 1
                    e = tick()
            main.send(('all', b'123456789012345', None))
            i, start, staged, attempt, rename, why = out.get()
            if mode != 'before':
                with lock:
                    cancel[0] = 1
                    e = tick()
            main.send(None)
            proc.join(10)
            self.assertEqual(proc.exitcode, 0)
            r = dict(status='ok', arrival_ns=v, slot_start_ns=v, verdict_ns=v,
                    service_start_ns=e, stop_effective_ns=e, publish_attempt_ns=attempt,
                    visible_ns=rename or '', first_read_ns='', flag='1', attributed_stop='1' if why == 'stop' else '0',
                    observed_until_ns=tick())
            self.assertEqual(why == 'publish', (d / '0.pub').exists())
            self.assertFalse((d / '0.part').exists())
            if mode == 'before':
                self.assertLess(e, attempt)
                self.assertEqual(outcome(r, True), 'prevented')
            else:
                self.assertGreater(e, rename)
                self.assertEqual(outcome(r, True), 'early_escape')
                r['visible_ns'] = ''
                self.assertEqual(outcome(r, True), 'unknown')

    def test_no_reader_on_visible_file(self):
        self.boundary('after')

    def test_preexisting_stop(self):
        self.boundary('before')

    def test_tie_no_credit(self):
        r = dict(status='ok', arrival_ns=0, slot_start_ns=1, verdict_ns=2,
                service_start_ns=3, stop_effective_ns=5, publish_attempt_ns=5, visible_ns='',
                first_read_ns='', flag='1', attributed_stop='1', observed_until_ns=8)
        self.assertEqual(outcome(r, True), 'unknown')
if __name__ == '__main__':
    unittest.main()

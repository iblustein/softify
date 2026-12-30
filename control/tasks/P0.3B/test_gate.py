import unittest
import json
from gate import MODEL, Policy


def body(i=0, **extra):
    data = dict(messages=[dict(role='user',content=str(i))],stream=True,model=MODEL,max_tokens=2048)
    return json.dumps({**data,**extra}).encode()


class Gate(unittest.TestCase):
    def test_limits(self):
        p = Policy()
        for i in range(12):
            p.admit('/v1/messages',body(i))
        with self.assertRaises(ValueError):
            p.admit('/v1/messages',body(12))

    def test_duplicate(self):
        p = Policy()
        p.admit('/v1/messages',body())
        with self.assertRaises(ValueError):
            p.admit('/v1/messages',body())

    def test_timeout(self):
        p = Policy()
        p.deadline = 0
        with self.assertRaises(ValueError):
            p.admit('/v1/messages',body())

    def test_reject(self):
        for path,raw in [('/other',body()),('/v1/messages',b' '*90001)] + [
            ('/v1/messages',body(**x)) for x in [
                dict(model='other'),dict(max_tokens=2049),dict(stream=False),
                dict(tools=[dict(name='Bash')]),dict(mcp_servers=[]),dict(container='external')]]:
            p = Policy()
            with self.assertRaises(ValueError):
                p.admit(path,raw)
            with self.assertRaises(ValueError):
                p.admit('/v1/messages',body())


if __name__ == '__main__':
    unittest.main()

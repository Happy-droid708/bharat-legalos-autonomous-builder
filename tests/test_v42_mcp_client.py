from __future__ import annotations
import io, json, sys, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from core.mcp_client import MCPHTTPClient
from core.mcp_router import DynamicMCPRouter

class FakeResponse:
    def __init__(self,payload,content_type="application/json",session="session-1"):
        self.raw=payload; self.headers={"Content-Type":content_type,"Mcp-Session-Id":session}
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def read(self): return self.raw.encode()

class TestMCPHTTPClient(unittest.TestCase):
    def test_initialize_discover_and_call_with_bearer_token(self):
        responses=[
            FakeResponse(json.dumps({"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26"}})),
            FakeResponse(""),
            FakeResponse(json.dumps({"jsonrpc":"2.0","id":2,"result":{"tools":[
                {"name":"lookup","inputSchema":{"type":"object","required":["q"],
                 "properties":{"q":{"type":"string"}},"additionalProperties":False},
                 "annotations":{"readOnlyHint":True,"idempotentHint":True}}
            ]}})),
            FakeResponse(json.dumps({"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"ok"}]}}))
        ]
        captured=[]
        def fake_urlopen(req,timeout):
            captured.append(req)
            return responses.pop(0)
        client=MCPHTTPClient("https://mcp.example.test/mcp",token_provider=lambda:"short-lived-token")
        with patch("urllib.request.urlopen",side_effect=fake_urlopen):
            client.initialize()
            router=DynamicMCPRouter()
            names=client.connect_router(router,"research")
            self.assertEqual(names,["research.lookup"])
            result=router.invoke("research.lookup",{"q":"BNS"})
        self.assertTrue(result["ok"])
        self.assertEqual(captured[0].get_header("Authorization"),"Bearer short-lived-token")
        self.assertEqual(captured[2].get_header("Mcp-session-id"),"session-1")

    def test_rejects_plaintext_non_loopback_endpoint(self):
        with self.assertRaises(ValueError):
            MCPHTTPClient("http://mcp.example.test/mcp")

if __name__=="__main__": unittest.main()

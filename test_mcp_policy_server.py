import io
import json
import unittest
from unittest import mock

import mcp_policy_server


class McpPolicyServerTest(unittest.TestCase):
    def test_initialize(self):
        response = mcp_policy_server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05"},
            }
        )

        self.assertEqual("local-policy-api-readonly", response["result"]["serverInfo"]["name"])
        self.assertEqual({"tools": {}}, response["result"]["capabilities"])

    def test_tools_list(self):
        response = mcp_policy_server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})

        tool_names = {tool["name"] for tool in response["result"]["tools"]}
        self.assertEqual({"list_policies", "search_policies", "get_policy"}, tool_names)

    @mock.patch("mcp_policy_server.api_get")
    def test_list_policies_tool(self, api_get):
        api_get.return_value = {"policies": [{"id": "incident-response"}]}

        response = mcp_policy_server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "list_policies", "arguments": {}},
            }
        )

        api_get.assert_called_once_with("/policies")
        payload = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual("incident-response", payload["policies"][0]["id"])

    @mock.patch("mcp_policy_server.api_get")
    def test_search_policies_tool_filters_arguments(self, api_get):
        api_get.return_value = {"policies": []}

        mcp_policy_server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "search_policies",
                    "arguments": {"type": "network", "q": "firewall", "ignored": "value"},
                },
            }
        )

        api_get.assert_called_once_with("/policies", {"type": "network", "q": "firewall"})

    @mock.patch("mcp_policy_server.api_get")
    def test_get_policy_tool(self, api_get):
        api_get.return_value = {"policy": {"id": "network-segmentation"}}

        response = mcp_policy_server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "get_policy", "arguments": {"policy_id": "network-segmentation"}},
            }
        )

        api_get.assert_called_once_with("/policies/network-segmentation")
        payload = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual("network-segmentation", payload["policy"]["id"])


if __name__ == "__main__":
    unittest.main()

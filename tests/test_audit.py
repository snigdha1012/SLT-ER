"""Verify that attempted unknown tools cannot pass the audit as executed tools."""

import unittest

from scripts.evaluation.audit import verify_rejected_tools


class RejectedToolTests(unittest.TestCase):
    def test_missing_or_successful_unknown_tool_fails(self):
        call = {'type': 'tool/call', 'data': {'name': 'shell', 'callId': 'a'}}
        with self.assertRaises(AssertionError):
            verify_rejected_tools([call])
        result = {'type': 'tool/result', 'data': {
            'message': {'source': {'callId': 'a'}, 'content': [
                {'type': 'tool-result', 'isError': False}]}}}
        with self.assertRaises(AssertionError):
            verify_rejected_tools([call, result])

    def test_explicit_runtime_rejection_is_recorded(self):
        events = [
            {'type': 'tool/call', 'data': {'name': 'shell', 'callId': 'a'}},
            {'type': 'tool/result', 'data': {
                'error': {'code': 'UNKNOWN_TOOL'},
                'message': {'source': {'callId': 'a'}, 'content': [
                    {'type': 'tool-result', 'isError': True}]}}},
        ]
        self.assertEqual(verify_rejected_tools(events), {'shell': 1})

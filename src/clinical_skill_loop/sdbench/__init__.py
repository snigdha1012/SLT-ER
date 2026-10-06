"""SDBench-style sequential diagnosis benchmark on MIMIC-CDM (after Nori et al., 2025).

Cases open with a short abstract; the agent asks questions (ask_question) and orders tests
(order_test) through a Gatekeeper that answers in clinical language, returns recorded results
exactly, and generates realistic synthetic results for tests the record lacks (flagged in the
case log, never to the agent). Costs follow the paper: $300 per physician visit plus CPT-priced
tests. A Judge scores diagnoses on the paper's five-point rubric (>= 4 correct).
"""

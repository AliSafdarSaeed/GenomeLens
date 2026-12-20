"""Step recorders for the dashboard animations.

Each tracer repeats the loop of one real algorithm on a small input and records
every step (pointers, letters compared, table cells, decisions) as a list of
plain dicts. The tracer's final answer must equal the real function's answer;
tests/test_tracers.py checks this on many random inputs, so an animation can
never drift from the code it explains. Tracers are for tiny inputs only.
"""

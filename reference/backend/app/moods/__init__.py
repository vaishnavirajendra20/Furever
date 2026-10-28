"""Daily dog mood tracking.

A lightweight owner observation log, not a clinical score. One canonical entry per dog
per calendar date (enforced by a unique constraint), so "save today" is always an upsert
rather than an append.
"""

"""Computer-vision model wrappers and geometry helpers.

Stages in ``app.pipeline.stages`` stay thin: they own the Evidence Packet and the
decisions. Everything that touches a model, a mask or a bounding box lives here, so it
can be tested without constructing a pipeline and swapped without touching a stage.
"""

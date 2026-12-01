"""Fresh native metadata is context, never a substitute for received camera video."""

import time


class NativeContext:
    def __init__(self):
        self.batch = None
        self.received = 0

    def update(self, batch):
        if self.batch is not None and batch.sequence <= self.batch["sequence"]:
            return False
        self.batch = batch.model_dump(mode="json")
        self.received = time.monotonic()
        return True

    def current(self):
        if self.batch is None or time.monotonic() - self.received > 0.5:
            return None
        return self.batch

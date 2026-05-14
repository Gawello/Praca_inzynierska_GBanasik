"""Bufor cykliczny klatek - thread-safe (producent/konsument)."""

import threading
from collections import deque
from typing import Optional, Any
import time
import logging

logger = logging.getLogger(__name__)


class FrameBuffer:
    """
    Thread-safe circular buffer for video frames.
    Supports multiple readers and writers with blocking/non-blocking operations.
    """

    def __init__(self, maxsize: int = 10):
        """Initialize frame buffer."""
        self.maxsize = maxsize
        self.buffer = deque(maxlen=maxsize)
        self.lock = threading.Lock()
        self.not_empty = threading.Condition(self.lock)
        self.not_full = threading.Condition(self.lock)
        self.closed = False

        logger.debug(f"FrameBuffer initialized with maxsize={maxsize}")

    def put(self, item: Any, block: bool = True, timeout: Optional[float] = None) -> bool:
        """Put an item into the buffer."""
        with self.not_full:
            if self.closed:
                raise ValueError("Cannot put to closed buffer")

            # Wait for space if buffer is full
            if block:
                end_time = time.time() + timeout if timeout is not None else None

                while len(self.buffer) >= self.maxsize:
                    if end_time is not None:
                        remaining = end_time - time.time()
                        if remaining <= 0:
                            raise TimeoutError("Timeout while waiting for buffer space")
                        self.not_full.wait(remaining)
                    else:
                        self.not_full.wait()

                    if self.closed:
                        raise ValueError("Buffer was closed while waiting")

            elif len(self.buffer) >= self.maxsize:
                return False  # Buffer full, non-blocking mode

            # Add item to buffer
            self.buffer.append(item)
            self.not_empty.notify()
            return True

    def get(self, block: bool = True, timeout: Optional[float] = None) -> Optional[Any]:
        """Get an item from the buffer."""
        with self.not_empty:
            # Wait for item if buffer is empty
            if block:
                end_time = time.time() + timeout if timeout is not None else None

                while len(self.buffer) == 0 and not self.closed:
                    if end_time is not None:
                        remaining = end_time - time.time()
                        if remaining <= 0:
                            raise TimeoutError("Timeout while waiting for buffer item")
                        self.not_empty.wait(remaining)
                    else:
                        self.not_empty.wait()

                if len(self.buffer) == 0 and self.closed:
                    return None  # Buffer closed and empty

            elif len(self.buffer) == 0:
                return None  # Buffer empty, non-blocking mode

            # Get item from buffer
            item = self.buffer.popleft()
            self.not_full.notify()
            return item

    def get_latest(self) -> Optional[Any]:
        """Get the latest (most recent) item from buffer without removing it."""
        with self.lock:
            if len(self.buffer) == 0:
                return None
            return self.buffer[-1]

    def clear(self):
        """Clear all items from buffer."""
        with self.lock:
            self.buffer.clear()
            self.not_full.notify_all()
            logger.debug("FrameBuffer cleared")

    def close(self):
        """
        Close the buffer and wake up all waiting threads.
        """
        with self.lock:
            self.closed = True
            self.not_empty.notify_all()
            self.not_full.notify_all()
            logger.debug("FrameBuffer closed")

    def is_empty(self) -> bool:
        """Check if buffer is empty."""
        with self.lock:
            return len(self.buffer) == 0

    def is_full(self) -> bool:
        """Check if buffer is full."""
        with self.lock:
            return len(self.buffer) >= self.maxsize

    def size(self) -> int:
        """Get current number of items in buffer."""
        with self.lock:
            return len(self.buffer)

    def __len__(self) -> int:
        """Get current number of items in buffer."""
        return self.size()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Example usage
if __name__ == "__main__":
    import random

    logging.basicConfig(level=logging.DEBUG)

    print("Testing FrameBuffer...")

    buffer = FrameBuffer(maxsize=5)

    # Producer thread
    def producer():
        for i in range(10):
            print(f"Producer: Putting item {i}")
            buffer.put(f"frame_{i}")
            time.sleep(random.uniform(0.1, 0.3))
        print("Producer: Done")

    # Consumer thread
    def consumer():
        while True:
            item = buffer.get(timeout=2.0)
            if item is None:
                print("Consumer: Buffer closed")
                break
            print(f"Consumer: Got item {item}, buffer size: {buffer.size()}")
            time.sleep(random.uniform(0.2, 0.5))

    # Start threads
    producer_thread = threading.Thread(target=producer)
    consumer_thread = threading.Thread(target=consumer)

    producer_thread.start()
    consumer_thread.start()

    producer_thread.join()
    buffer.close()
    consumer_thread.join()

    print("\nFrameBuffer test completed!")

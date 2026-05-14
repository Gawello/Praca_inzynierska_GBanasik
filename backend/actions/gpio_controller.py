"""Sterowanie GPIO Raspberry Pi (przekaznik, buzzer, LED). Tryb mock poza RPi."""

import logging
import time
from typing import Optional
from enum import Enum

from backend.config import config

logger = logging.getLogger(__name__)

# Try to import RPi.GPIO
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False
    logger.warning("RPi.GPIO not available - using mock GPIO controller")


class PinState(Enum):
    """GPIO pin states."""
    LOW = 0
    HIGH = 1


class GPIOController:
    """
    Controls GPIO pins for relay, buzzer, and LEDs.
    Automatically falls back to mock mode on non-Raspberry Pi systems.
    """

    def __init__(self, enable_gpio: bool = None):
        """Initialize GPIO controller."""
        self.enable_gpio = enable_gpio if enable_gpio is not None else config.gpio.enable_gpio
        self.mock_mode = not GPIO_AVAILABLE or not self.enable_gpio

        # Pin configuration
        self.relay_pin = config.gpio.relay_pin
        self.buzzer_pin = config.gpio.buzzer_pin
        self.led_red_pin = config.gpio.led_red_pin
        self.led_green_pin = config.gpio.led_green_pin
        self.relay_active_high = config.gpio.relay_active_high

        # State tracking
        self.relay_state = PinState.LOW
        self.buzzer_state = PinState.LOW
        self.led_red_state = PinState.LOW
        self.led_green_state = PinState.LOW

        # Initialize GPIO
        if not self.mock_mode:
            self._setup_gpio()
        else:
            logger.info("GPIO controller running in MOCK mode")

    def _setup_gpio(self):
        """Setup GPIO pins on Raspberry Pi."""
        try:
            # Set mode to BCM (Broadcom pin numbering)
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            # Setup output pins
            if self.relay_pin is not None:
                GPIO.setup(self.relay_pin, GPIO.OUT, initial=GPIO.LOW)
                logger.info(f"Relay pin {self.relay_pin} configured")

            if self.buzzer_pin is not None:
                GPIO.setup(self.buzzer_pin, GPIO.OUT, initial=GPIO.LOW)
                logger.info(f"Buzzer pin {self.buzzer_pin} configured")

            if self.led_red_pin is not None:
                GPIO.setup(self.led_red_pin, GPIO.OUT, initial=GPIO.LOW)
                logger.info(f"Red LED pin {self.led_red_pin} configured")

            if self.led_green_pin is not None:
                GPIO.setup(self.led_green_pin, GPIO.OUT, initial=GPIO.HIGH)  # Green on by default
                self.led_green_state = PinState.HIGH
                logger.info(f"Green LED pin {self.led_green_pin} configured")

            logger.info("GPIO setup completed successfully")

        except Exception as e:
            logger.error(f"Failed to setup GPIO: {e}")
            self.mock_mode = True
            logger.warning("Falling back to MOCK mode")

    def _set_pin(self, pin: Optional[int], state: PinState, pin_name: str = "pin"):
        """Set GPIO pin state."""
        if pin is None:
            logger.debug(f"{pin_name} is not configured")
            return

        if self.mock_mode:
            logger.info(f"[MOCK] Setting {pin_name} (pin {pin}) to {state.name}")
        else:
            try:
                gpio_value = GPIO.HIGH if state == PinState.HIGH else GPIO.LOW
                GPIO.output(pin, gpio_value)
                logger.debug(f"Set {pin_name} (pin {pin}) to {state.name}")
            except Exception as e:
                logger.error(f"Failed to set {pin_name}: {e}")

    # --- Relay Control ---

    def activate_relay(self):
        """Activate relay (stop production line)."""
        state = PinState.HIGH if self.relay_active_high else PinState.LOW
        self._set_pin(self.relay_pin, state, "Relay")
        self.relay_state = state
        logger.warning("Relay ACTIVATED - Production line stopped!")

    def deactivate_relay(self):
        """Deactivate relay (resume production line)."""
        state = PinState.LOW if self.relay_active_high else PinState.HIGH
        self._set_pin(self.relay_pin, state, "Relay")
        self.relay_state = state
        logger.info("Relay DEACTIVATED - Production line resumed")

    def is_relay_active(self) -> bool:
        """Check if relay is currently active."""
        if self.relay_active_high:
            return self.relay_state == PinState.HIGH
        else:
            return self.relay_state == PinState.LOW

    # --- Buzzer Control ---

    def buzzer_on(self):
        """Turn buzzer on."""
        self._set_pin(self.buzzer_pin, PinState.HIGH, "Buzzer")
        self.buzzer_state = PinState.HIGH

    def buzzer_off(self):
        """Turn buzzer off."""
        self._set_pin(self.buzzer_pin, PinState.LOW, "Buzzer")
        self.buzzer_state = PinState.LOW

    def buzzer_beep(self, duration: float = 0.5):
        """Make buzzer beep for specified duration."""
        self.buzzer_on()
        time.sleep(duration)
        self.buzzer_off()

    def buzzer_pattern(self, pattern: list, repeat: int = 1):
        """Play a beep pattern."""
        for _ in range(repeat):
            for on_time, off_time in pattern:
                self.buzzer_on()
                time.sleep(on_time)
                self.buzzer_off()
                time.sleep(off_time)

    # --- LED Control ---

    def led_red_on(self):
        """Turn red LED on (danger)."""
        self._set_pin(self.led_red_pin, PinState.HIGH, "Red LED")
        self.led_red_state = PinState.HIGH

    def led_red_off(self):
        """Turn red LED off."""
        self._set_pin(self.led_red_pin, PinState.LOW, "Red LED")
        self.led_red_state = PinState.LOW

    def led_green_on(self):
        """Turn green LED on (safe)."""
        self._set_pin(self.led_green_pin, PinState.HIGH, "Green LED")
        self.led_green_state = PinState.HIGH

    def led_green_off(self):
        """Turn green LED off."""
        self._set_pin(self.led_green_pin, PinState.LOW, "Green LED")
        self.led_green_state = PinState.LOW

    def set_status_leds(self, danger: bool):
        """Set LEDs based on danger status."""
        if danger:
            self.led_red_on()
            self.led_green_off()
        else:
            self.led_red_off()
            self.led_green_on()

    # --- Emergency Actions ---

    def trigger_emergency_alert(self, duration: float = 3.0):
        """Trigger full emergency alert (relay, buzzer, LEDs)."""
        logger.critical("EMERGENCY ALERT TRIGGERED!")

        # Activate all alarms
        self.activate_relay()
        self.led_red_on()
        self.led_green_off()

        # Buzzer pattern (rapid beeps)
        pattern = [(0.2, 0.2)]  # 200ms on, 200ms off
        repeats = int(duration / 0.4)
        self.buzzer_pattern(pattern, repeat=repeats)

    def clear_emergency_alert(self):
        """Clear emergency alert and return to normal state."""
        logger.info("Clearing emergency alert")

        self.deactivate_relay()
        self.buzzer_off()
        self.led_red_off()
        self.led_green_on()

    # --- Status and Cleanup ---

    def get_status(self) -> dict:
        """Get current GPIO status."""
        return {
            "mock_mode": self.mock_mode,
            "relay_active": self.is_relay_active(),
            "buzzer_on": self.buzzer_state == PinState.HIGH,
            "led_red_on": self.led_red_state == PinState.HIGH,
            "led_green_on": self.led_green_state == PinState.HIGH,
        }

    def cleanup(self):
        """Cleanup GPIO resources."""
        logger.info("Cleaning up GPIO controller...")

        # Turn everything off
        self.deactivate_relay()
        self.buzzer_off()
        self.led_red_off()
        self.led_green_on()

        # Cleanup GPIO
        if not self.mock_mode and GPIO_AVAILABLE:
            try:
                GPIO.cleanup()
                logger.info("GPIO cleanup completed")
            except Exception as e:
                logger.error(f"Error during GPIO cleanup: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()

    def __del__(self):
        """Destructor."""
        self.cleanup()


# Example usage
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("Testing GPIOController...")
    print("Note: This will use MOCK mode on non-Raspberry Pi systems\n")

    with GPIOController() as gpio:
        print(f"Status: {gpio.get_status()}\n")

        # Test relay
        print("Testing relay...")
        gpio.activate_relay()
        time.sleep(1)
        gpio.deactivate_relay()
        time.sleep(1)

        # Test buzzer
        print("Testing buzzer...")
        gpio.buzzer_beep(0.5)
        time.sleep(1)

        # Test LEDs
        print("Testing LEDs...")
        gpio.led_red_on()
        gpio.led_green_off()
        time.sleep(1)
        gpio.led_red_off()
        gpio.led_green_on()
        time.sleep(1)

        # Test emergency alert
        print("Testing emergency alert...")
        gpio.trigger_emergency_alert(duration=2.0)
        time.sleep(0.5)
        gpio.clear_emergency_alert()

        print(f"\nFinal status: {gpio.get_status()}")

    print("\nGPIOController test completed!")

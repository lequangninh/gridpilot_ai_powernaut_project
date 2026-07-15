from device_simulator import SimulatorRegistry

# Process-wide singleton: the simulated fleet has no persistence of its own,
# so every component that needs to read/command a device (ingestion, the AI
# agent's tools, demo failure-injection endpoints) shares this one instance.
registry = SimulatorRegistry()

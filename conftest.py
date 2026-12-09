import os
import tempfile

os.environ["WIFI_OFFLINE"] = "1"
os.environ["TICKET_BACKEND"] = "mock"
os.environ["MOCK_TICKET_DIR"] = tempfile.mkdtemp(prefix="wifi_test_tickets_")

import os,tempfile,unittest
from app import app
class TestApp(unittest.TestCase):
    def setUp(self):
        self.client=app.test_client()
    def test_health(self):
        self.assertEqual(self.client.get("/health").status_code,200)
    def test_metrics(self):
        self.assertIn(b"cloudtask",self.client.get("/metrics").data)
    def test_tasks(self):
        self.assertEqual(self.client.post("/api/tasks",json={"title":"test"}).status_code,201)
        self.assertEqual(self.client.get("/api/tasks").status_code,200)
if __name__=="__main__": unittest.main()

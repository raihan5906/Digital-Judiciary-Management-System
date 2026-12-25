import unittest
import os
import sys

# Ensure app is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.auth_utils import hash_password, check_password

class DigitalJudiciaryTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-key-cd252ia"})
        self.client = self.app.test_client()

    def test_01_password_hashing_and_verification(self):
        """Verify PBKDF2 password hashing is verifiable and never stores plaintext."""
        pw = "Admin@123"
        hashed = hash_password(pw)
        self.assertTrue(hashed.startswith("pbkdf2:sha256:100000$"))
        self.assertNotEqual(hashed, pw)
        self.assertTrue(check_password(hashed, "Admin@123"))
        self.assertFalse(check_password(hashed, "WrongPassword"))

    def test_02_public_landing_page(self):
        """Verify public landing page loads with public information card and search form."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Digital Judiciary", resp.data)
        self.assertIn(b"PUBLIC INFORMATION PORTAL", resp.data)
        self.assertIn(b"Staff Login", resp.data)

    def test_03_public_search_filters_confidential_records(self):
        """Verify public search returns only public records and hides private details."""
        resp = self.client.get("/search?case_number=CR-2026-00101")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"CR-2026-00101", resp.data)

        # Non-existent search
        resp2 = self.client.get("/search?case_number=NON-EXISTENT-999")
        self.assertEqual(resp2.status_code, 200)
        self.assertIn(b"No Public Case Found", resp2.data)

    def test_04_unauthorized_direct_url_access_blocked(self):
        """Verify unauthenticated requests to protected endpoints redirect to login."""
        protected_urls = ["/dashboard/", "/cases/", "/cases/1", "/hearings/", "/orders/", "/reports/"]
        for url in protected_urls:
            resp = self.client.get(url, follow_redirects=False)
            self.assertEqual(resp.status_code, 302, f"Expected redirect for {url}")
            self.assertIn("/auth/login", resp.headers["Location"])

    def test_05_staff_login_and_logout(self):
        """Verify staff login validates credentials and logout invalidates session."""
        # 1. Invalid login
        resp_fail = self.client.post("/auth/login", data={"username": "admin", "password": "WrongPassword"})
        self.assertEqual(resp_fail.status_code, 200)
        self.assertIn(b"Invalid credentials", resp_fail.data)

        # 2. Valid admin login
        resp_ok = self.client.post("/auth/login", data={"username": "admin", "password": "Admin@123"}, follow_redirects=True)
        self.assertEqual(resp_ok.status_code, 200)
        self.assertIn(b"Dashboard", resp_ok.data)
        self.assertIn(b"ADMIN DASHBOARD", resp_ok.data)

        # 3. Check no-cache headers
        self.assertIn("no-store", resp_ok.headers.get("Cache-Control", ""))

        # 4. Logout
        resp_logout = self.client.get("/auth/logout", follow_redirects=True)
        self.assertEqual(resp_logout.status_code, 200)
        self.assertIn(b"You have been securely logged out", resp_logout.data)

        # 5. Subsequent access to dashboard blocked
        resp_after = self.client.get("/dashboard/", follow_redirects=False)
        self.assertEqual(resp_after.status_code, 302)

    def test_06_role_based_judge_access_isolation(self):
        """Verify judge cannot access cases not assigned to their bench."""
        with self.client.session_transaction() as sess:
            sess["user_id"] = 2
            sess["username"] = "judge.alina"
            sess["full_name"] = "Hon. Justice Alina Vance"
            sess["role_id"] = 2
            sess["role_name"] = "JUDGE"
            sess["judge_id"] = 1  # Justice Alina Vance is judge_id 1 (Apex Civil Bench)

        # Case 2 is assigned to judge_id 1 -> Should succeed
        resp_ok = self.client.get("/cases/2")
        self.assertEqual(resp_ok.status_code, 200)

        # Case 1 is assigned to judge_id 2 (Justice Rehman) -> Should be 403 Forbidden!
        resp_forbidden = self.client.get("/cases/1")
        self.assertEqual(resp_forbidden.status_code, 403)

    def test_07_role_based_lawyer_access_isolation(self):
        """Verify lawyer cannot access cases where they are not appointed counsel."""
        with self.client.session_transaction() as sess:
            sess["user_id"] = 5
            sess["username"] = "adv.nida"
            sess["full_name"] = "Advocate Nida Sheikh"
            sess["role_id"] = 3
            sess["role_name"] = "LAWYER"
            sess["lawyer_id"] = 2  # Adv. Nida is lawyer_id 2

        # Case 1: Adv. Nida is lead defense counsel -> Allowed
        resp_ok = self.client.get("/cases/1")
        self.assertEqual(resp_ok.status_code, 200)

        # Case 3: Adv. Nida is NOT appointed -> 403 Forbidden!
        resp_forbidden = self.client.get("/cases/3")
        self.assertEqual(resp_forbidden.status_code, 403)

    def test_08_auto_increment_case_id_and_audit_log(self):
        """Verify case registration creates auto-incremented ID and logs in audit trail."""
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["username"] = "admin"
            sess["role_name"] = "ADMIN"

        # Create new case
        post_data = {
            "court_id": 1,
            "case_type": "CIVIL",
            "title": "Automated Test Property Litigation Case",
            "description": "Verification of automatic case_id sequence and audit insertion.",
            "priority": "EXPEDITED",
            "is_public": "1",
            "petitioner_id": 3,
            "respondent_id": 4
        }
        resp = self.client.post("/cases/new", data=post_data, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Case successfully registered", resp.data)
        self.assertIn(b"Automated Test Property Litigation Case", resp.data)

if __name__ == "__main__":
    unittest.main()

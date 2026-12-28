import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).parents[1] / "app.py"
PARTICIPANTS = {
    "Jane": "jane.smith@acme-example.com",
    "John": "john.doe@acme-example.com",
    "Bob": "robert.lambda@acme-example.com",
}


def click(app: AppTest, label: str) -> None:
    """Click the button with the given label and rerun the app.

    Args:
        app: app under test
        label: label of the button to click
    """
    next(button for button in app.button if button.label == label).click().run()


class TestApp(unittest.TestCase):
    def setUp(self) -> None:
        self.app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.assert_no_exception()

    def assert_no_exception(self) -> None:
        self.assertEqual([exception.value for exception in self.app.exception], [])

    def button_labels(self) -> list[str]:
        return [button.label for button in self.app.button]

    def send_emails(self, mock_smtp: MagicMock, test_run: bool) -> MagicMock:
        """Generate assignments, then fill in and submit the email form.

        Args:
            mock_smtp: mock for the SMTP class
            test_run: whether to tick the "Test Run" checkbox
        Returns:
            Mock for the SMTP server that the app connected to
        """
        server: MagicMock = mock_smtp.return_value
        server.sendmail.return_value = {}
        click(self.app, "Generate Assignments")
        click(self.app, "Send Emails")
        server_input, sender_input, password_input = self.app.text_input
        server_input.input("localhost:2525")
        sender_input.input("santa@acme-example.com")
        password_input.input("NoOneCanGuess1234")
        if test_run:
            self.app.checkbox[0].check()
        click(self.app, "Send")
        self.assert_no_exception()
        mock_smtp.assert_called_once_with("localhost:2525")
        server.login.assert_called_once_with("santa@acme-example.com", "NoOneCanGuess1234")
        recipients = [call.args[1] for call in server.sendmail.call_args_list]
        self.assertCountEqual(recipients, PARTICIPANTS.values())
        return server

    def test_initial_page___only_generate_is_available(self) -> None:
        self.assertEqual(self.button_labels(), ["Generate Assignments"])

    def test_view_assignments___shows_valid_assignment_and_disables_sending(self) -> None:
        click(self.app, "Generate Assignments")
        click(self.app, "View Assignments")
        self.assert_no_exception()
        assignments = json.loads(self.app.code[0].value)
        self.assertEqual(assignments.keys(), PARTICIPANTS.keys())
        self.assertCountEqual(assignments.values(), PARTICIPANTS.values())
        for name, email in assignments.items():
            self.assertNotEqual(email, PARTICIPANTS[name])
        self.assertNotIn("Send Emails", self.button_labels())

    @patch("smtplib.SMTP")
    def test_send_emails___mails_everyone_and_disables_viewing(self, mock_smtp: MagicMock) -> None:
        server = self.send_emails(mock_smtp, test_run=False)
        for call in server.sendmail.call_args_list:
            self.assertNotIn("THIS IS JUST A TEST", call.args[2])
        self.assertEqual(self.button_labels(), ["Generate Assignments"])

    @patch("smtplib.SMTP")
    def test_send_emails_test_run___marks_mails_as_test_and_keeps_choices(self, mock_smtp: MagicMock) -> None:
        server = self.send_emails(mock_smtp, test_run=True)
        for call in server.sendmail.call_args_list:
            self.assertIn("THIS IS JUST A TEST", call.args[2])
        self.assertEqual(self.button_labels(), ["Generate Assignments", "View Assignments", "Send Emails"])

import os
import unittest
from unittest.mock import patch

from flask import Flask

from utils.config import configure_app


class ConfigureAppTests(unittest.TestCase):
    def test_development_defaults_allow_local_http(self):
        with patch.dict(os.environ, {}, clear=True):
            app = Flask(__name__)
            configure_app(app)

        self.assertEqual(app.config['SESSION_COOKIE_SAMESITE'], 'Lax')
        self.assertFalse(app.config['SESSION_COOKIE_SECURE'])
        self.assertEqual(
            app.config['SQLALCHEMY_DATABASE_URI'],
            'sqlite:///mydatabase.db',
        )

    def test_production_requires_secret_and_defaults_to_secure_cross_site_cookie(self):
        with patch.dict(os.environ, {'APP_ENV': 'production'}, clear=True):
            app = Flask(__name__)
            with self.assertRaises(RuntimeError):
                configure_app(app)

        with patch.dict(
            os.environ,
            {'APP_ENV': 'production', 'SECRET_KEY': 'test-secret'},
            clear=True,
        ):
            app = Flask(__name__)
            configure_app(app)

        self.assertEqual(app.config['SESSION_COOKIE_SAMESITE'], 'None')
        self.assertTrue(app.config['SESSION_COOKIE_SECURE'])

    def test_same_site_none_cannot_be_configured_without_secure_cookie(self):
        with patch.dict(
            os.environ,
            {
                'SESSION_COOKIE_SAMESITE': 'None',
                'SESSION_COOKIE_SECURE': 'false',
            },
            clear=True,
        ):
            app = Flask(__name__)
            with self.assertRaises(ValueError):
                configure_app(app)


if __name__ == '__main__':
    unittest.main()

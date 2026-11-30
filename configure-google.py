"""Configure the Google Routes key for the existing local Compose planner."""
from scripts.configure_google_key import configure

if __name__ == '__main__':
    configure('GOOGLE_MAPS_API_KEY', 'Google Routes API key (hidden): ')

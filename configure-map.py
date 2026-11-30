"""Configure the website-restricted Maps display key for local Compose."""
from scripts.configure_google_key import configure

if __name__ == '__main__':
    configure('GOOGLE_MAPS_BROWSER_KEY', 'Google Maps JavaScript website-restricted key (hidden): ')


from pathlib import Path
import requests
import acoustid
import pickle
import os
from dotenv import load_dotenv
load_dotenv()

class Jellyfin:
    def __init__(self):
        self.base_url: str = os.environ["JELLYFIN_BASE_URL"]
        self.token: str = ""
        self.user_id: str = ""
        self.login()

        self.temp_folder: str = os.environ["TEMP_FOLDER_PATH"]

    def login(self):
        r = requests.post(
            self.base_url+"/Users/AuthenticateByName",
            headers={
                "Content-Type": "application/json",
                "X-Emby-Authorization": "MediaBrowser Client=\"Plex2JFCopier\", Device=\"Web\", DeviceId=\"Plex2JFCopier\", Version=\"1.0\""
            },
            json={
                "Username": os.environ["JELLYFIN_USERNAME"],
                "Pw": os.environ["JELLYFIN_PASSWORD"]
            }
        )
        self.token = r.json()["AccessToken"]
        self.user_id = r.json()["User"]["Id"]

    def create_playlist(self, title: str) -> str:
        r = requests.post(
            self.base_url+"/Playlists",
            json={
                'Name': title,
                'UserId': self.user_id,
                'MediaType': 'Audio',
                'Ids': [],
                'IsPublic' : False
            },
            headers={
                "X-Emby-Token": self.token
            },
        )
        return r.json()["Id"]
    
    def add_track_to_playlist(self, playlist_id: str, track_id: str):
        r = requests.post(
            self.base_url+"/Playlists/"+playlist_id+"/Items",
            params={
                'Ids': track_id,
                'UserId': self.user_id,
            },
            headers={
                "X-Emby-Token": self.token
            }
        )

    def download_track(self, track_id: str):
        r = requests.get(
            self.base_url+"/Items/"+track_id+"/Download",
            headers={
                "X-Emby-Token": self.token
            }
        )
        Path(self.temp_folder+"/jftrack.wav").write_bytes(r.content)

    def scrape_acoustids(self):
        r = requests.get(
            self.base_url+"/Items?includeItemTypes=Audio&recursive=true",
            headers={
                "X-Emby-Token": self.token
            }
        )
        items = r.json()["Items"]
        number_of_items: int = len(items)
        fingerprint_database: dict = {}
        for index, item in enumerate(items):
            print(f"Track {index+1} of {number_of_items}: {item['Name']} / {item['Album']} / {item['AlbumArtist']}")
            self.download_track(item["Id"])
            fingerprint = acoustid.fingerprint_file(self.temp_folder+"/jftrack.wav")
            fingerprint_database[fingerprint] = (item["Id"], item["Name"], item["Album"], item["AlbumArtist"])
        Path("fingerprints.db").write_bytes(pickle.dumps(fingerprint_database))
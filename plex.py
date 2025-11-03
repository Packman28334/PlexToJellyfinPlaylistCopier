
from plexapi.server import PlexServer
import os
import acoustid
from dotenv import load_dotenv
load_dotenv()

class Plex:
    def __init__(self):
        # TODO: remove
        self.plex_server: PlexServer = PlexServer(os.environ["PLEX_BASE_URL"], os.environ["PLEX_TOKEN"])
        self.temp_folder: str = os.environ["TEMP_FOLDER_PATH"]

    def get_tracks_in_playlsit(self, playlist_name: str) -> list[str]:
        return [f"{track.title} // {track.album().title} // {track.artist().title}" for track in self.plex_server.playlist(playlist_name).items()]

    def find(self, track: str, album: str, artist: str):
        results = self.plex_server.search(track, mediatype="track", limit=20)
        for result in results:
            if result.title == track and result.album().title == album and result.artist().title == artist:
                return result
        print(f"COULD NOT FIND {track} / {album} / {artist}")
    
    def download_and_get_acoustid(self, track):
        track.download(self.temp_folder)

        for file in os.listdir(self.temp_folder):
            if file != "jftrack.wav":
                fingerprint = acoustid.fingerprint_file(self.temp_folder+"/"+file)
                os.remove(self.temp_folder+"/"+file)
                return fingerprint
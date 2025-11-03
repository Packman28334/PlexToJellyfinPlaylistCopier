
from pathlib import Path
import acoustid
import pickle
import difflib
import time

from jellyfin import Jellyfin
from plex import Plex

jellyfin: Jellyfin = Jellyfin()
plex: Plex = Plex()

fingerprint_database: dict = pickle.loads(Path("fingerprints.db").read_bytes())

playlist_name: str = input("Playlist name: ")

tracks = plex.get_tracks_in_playlsit(playlist_name)

playlist_id: str = jellyfin.create_playlist(playlist_name)

start_search_time = time.time()

for track_index, track in enumerate(tracks):
    start_search_track_time = time.time()

    name, album, artist = track.split(" // ")
    print(f"Searching track {track_index+1} of {len(tracks)}: {name} / {album} / {artist}")

    result = plex.find(name, album, artist)
    target_fingerprint = plex.download_and_get_acoustid(result)

    best_similarity: float = 0.0
    best_id: str = ""

    index: int = 0
    for listing_fingerprint, (listing_id, listing_name, listing_album, listing_artist) in sorted(fingerprint_database.items(), key=lambda x: difflib.SequenceMatcher(None, f"{x[1][1]} // {x[1][2]} // {x[1][3]}", track).ratio(), reverse=True):
        try:
            similarity: float = acoustid.compare_fingerprints(target_fingerprint, listing_fingerprint)
            if similarity > best_similarity:
                best_similarity = similarity
                best_id = listing_id
        except ZeroDivisionError:
            pass
        
        # conditions to end early since each 1,000 songs is 1 minute
        if index > 50 and best_similarity > 0.9: # good enough(tm)
            break
        if index > 1000: # cut our losses
            break

        index += 1

    if best_similarity > 0.6:
        jellyfin.add_track_to_playlist(playlist_id, best_id)
        print(f"Found track in {round(time.time()-start_search_track_time)} seconds")
    else:
        print(f"COULD NOT FIND TRACK in {round(time.time()-start_search_track_time)} seconds")

print(f"Populated playlist in {round(time.time()-start_search_time)} seconds")
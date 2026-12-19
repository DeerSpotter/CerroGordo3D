# CerroGordo3D

Explore the Cerro Gordo mine in a rotating historical section and compare timestamped previews from 25 Ghost Town Living episodes.

Open `index.html` with the `episodes` folder alongside it. No build or account is required. From a local checkout you can also run `python3 -m http.server 8000` and open http://localhost:8000.

Drag to rotate, choose a depth, or switch to **86 plan**. Use **Compare** to pin a frame while browsing a second episode. Click a timestamp to check the original footage.

## Evidence and limitations

- The [USGS Professional Paper 408](https://doi.org/10.3133/pp408) historical section and upper workings plan come from figures 18 and 23. Dashed lines show projected extents. Only selected upper workings have plan geometry.
- The 5,048 preview samples are from [Ghost Town Living](https://www.youtube.com/@ghosttownliving). The episode index is partial. Some entries are related trips outside Union.
- Preview times are approximate. Video cuts and gaps between samples leave camera paths unresolved. Similar landmarks are candidates for comparison.
- This independent historical visualization is unsuitable for underground navigation.

Episode preview data is stored by YouTube video ID in `episodes/`. Video imagery belongs to its respective rights holders.

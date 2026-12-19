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

## Frame extraction

The catalog in [videos.json](videos.json) covers 125 uploads returned by the channel's Videos tab, including the 25 atlas episodes. Shorts, live streams and private uploads were outside this snapshot. An entry does not imply an underground visit.

[Run the extractor](https://github.com/DeerSpotter/CerroGordo3D/actions/workflows/frames.yml) with a blank video field for the catalog or set one YouTube ID. Changing the catalog on main triggers a batch. The 25 independent groups run at most three at once. Jobs continue through individual failures, publish results and report failure if any full download or decode failed. Public YouTube downloads can fail from hosted runners.

Each successful download must exceed 500,000 bytes. FFmpeg decodes every video frame to JPEG without frame-rate conversion. The default retains a grayscale 8×8 signature, index and size for every frame plus every 300th JPEG starting with the first. The signatures are for coarse comparison, not photogrammetry. To retain all full-size JPEGs, select one ID and enable keep. This can require multiple GB. GitHub artifacts expire after one day. Results do not automatically change the atlas.

Contact sheets are independent lower-resolution storyboard samples ordered left to right in rows of ten. The report gives the sample interval. A preview-only result has zero full frames. Inspect the job summary and diagnostics.log for failures.

For local runs use Python 3.11+, Node 22 and FFmpeg on PATH. Choose a new output directory each time.

```sh
python -m pip install Pillow 'yt-dlp[default]'
python tools/test_frames.py
python tools/frames.py --preview-only --out previews
python tools/frames.py --id=6c7MiqYdTEw --keep --out pump
```

### Preview browser

Open [Channel footage](footage.html) through the local HTTP server or a static site deployment. It includes the entire catalog regardless of title, so a video about renovations can be checked for underground clips. Each tile links to the approximate playback time. These low-resolution sheets are independent of full-frame extraction results. To regenerate the browser assets, run `python tools/catalog.py previews` after a complete preview run, or pass the unpacked artifact directories. The tool checks dimensions and coverage before replacing the catalog.

## 3D frame viewer

Open [the 3D viewer](shell.html) or select **3D view** on an eligible atlas frame. **3D sample** opens a selected view from the same episode when the current frame is outside the processed range. Drag to orbit, choose Cutaway to remove the near half, or use Camera to return to the original perspective. Save PLY exports a complete colored mesh in arbitrary local units. The background grid has no physical scale.

The browser projects a 160 × 90 depth estimate onto camera rays using an assumed field of view. Each image has its own depth normalization. Large jumps leave gaps in the mesh. A camera cut, moving person or deep shadow can produce misleading surfaces. No route, distance, or tunnel connection can be established from this viewer alone.

The depth builder uses [Depth Anything V2 Small](https://huggingface.co/onnx-community/depth-anything-v2-small) with reduced input resolution on selected ranges of the existing episode previews. It finds adjacent SIFT correspondences and estimates a planar homography with RANSAC. Matches need 14 inliers, a 65% inlier ratio and 12% spatial coverage. During blending, only pixels with similar color and relative depth contribute. Reused footage and stationary shots can match. This is a visual estimate without calibrated multi-view triangulation.

To regenerate, install numpy, onnxruntime and opencv-python-headless. Download the model's onnx/model_quantized.onnx. From the project root run:

```sh
python tools/depth.py /path/to/model_quantized.onnx
python tools/depth_index.py
```

Three.js r160 is included under the MIT license in vendor/.

## Continuous walks

[Open the mesh viewer](scene.html) to inspect a local triangle PLY or OBJ. Files stay on your device. OBJ material files and splats are unsupported. Orbit, pan, zoom and toggle wireframe. Display units are normalized. An existing single-frame export is useful for testing the viewer but does not become a multi-view reconstruction when loaded.

Use a local video you can process. Select a continuous shot with some translation, stable lighting and visible rock texture. Do not turn widely spaced storyboard samples into a fake camera path. The wrapper checks for abrupt brightness changes and incomplete clips. A flashlight can cause a false positive and some edits can evade the check. Review the clip manually. No people masking or route registration is performed.

Install FFmpeg and Python packages numpy, opencv-python-headless and trimesh in the environment used for the selected backend. Install one backend separately following its upstream instructions. The command interfaces were checked at [humanoid-video-to-3D](https://github.com/ptrckfrnk/humanoid-video-to-3D/tree/b5fbe42fe444328e9b660ed08e6f54f88ed3beb5) and [recon3d](https://github.com/jashshah999/recon3d/tree/e40cd91de0d379a4d87110f824054c75393bc1ca). These examples use an illustrative 12-second clip. Use a new output directory per run.

```sh
python tools/walk.py walk.mp4 check --start 4 --duration 12
python tools/walk.py walk.mp4 first --start 4 --duration 12 --humanoid /path/to/humanoid-video-to-3D
python tools/walk.py walk.mp4 second --start 4 --duration 12 --recon3d
```

The first command prepares only the clip. The alternatives request TSDF meshing with the backend's selected model or recon3d with VGGT. Open first/model/scene_mesh.ply or second/model/scene.obj in the viewer. The wrapper checks mesh integrity and writes walk.json. Scale and camera locations remain unverified. Clip checks and mesh import have been tested. End-to-end inference on mine footage has not been verified. Models and weights are subject to their upstream licenses.

The mesh loaders and controls are from Three.js 0.160.1. To rebuild vendor/mesh-io.js install three@0.160.1 and esbuild, then run `npx esbuild tools/viewer-entry.js --bundle --format=iife --global-name=MeshIO --minify --outfile=vendor/mesh-io.js`.

### Prepare a YouTube segment

Install FFmpeg and Node.js on PATH, plus `python -m pip install -U "yt-dlp[default]" opencv-python-headless numpy trimesh`. Use an unused output directory. Times are seconds from the episode start. This example tests a candidate range, 22:50–23:20, whose continuity is unknown.

```sh
python tools/walk.py "https://www.youtube.com/watch?v=6c7MiqYdTEw" level700 --start 1370 --duration 30 --recon3d
```

Omit `--recon3d` to prepare and check footage without installing a model. The download must exceed 500 KiB. Inspect walk.mp4 for motion, overlays and subtle edits the brightness check may miss. Cut times in walk.json are relative to the clip. Access errors stop processing. The tool never substitutes storyboard images. Keep footage and logs local.

Add `--stream` to pipe the requested range from yt-dlp into FFmpeg. Only the bounded walk.mp4 is saved for OpenCV and the batch model. Both processes must succeed. Streaming needs the same media access as a file download. The 500 KiB check applies to walk.mp4 in this mode.

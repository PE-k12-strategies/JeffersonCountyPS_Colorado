# Jefferson County Public Schools — Colorado Dashboards

Static dashboards for JeffCo facility planning and room standards, published via [GitHub Pages](https://pages.github.com/).

**Repository:** [PE-k12-strategies/JeffersonCountyPS_Colorado](https://github.com/PE-k12-strategies/JeffersonCountyPS_Colorado)

## Dashboards

| Dashboard | Path | Status |
|-----------|------|--------|
| Facility Plan Viewer | [`dashboards/facility-plan-viewer/`](dashboards/facility-plan-viewer/) | Adams ES (Facility 101) pilot |

## Local development

Serve the repo root over HTTP (required for SVG `fetch`):

```powershell
cd "JeffersonCountyPS_Colorado"
py -m http.server 8080
```

Open [http://localhost:8080/dashboards/facility-plan-viewer/](http://localhost:8080/dashboards/facility-plan-viewer/)

## Rebuild Adams ES plan data

Source CAD and schedule data live in the sibling **`JeffCo Room Standards`** folder. From this repo:

```powershell
py scripts\build_adams_plan.py
```

This reads:

- `../JeffCo Room Standards/JeffCo supporting documents/cad_data/101.js`
- `../JeffCo Room Standards/Jeffco Room Schedule - QAQC - supabase.csv`

And writes:

- `dashboards/facility-plan-viewer/svg/101_AdamsES.svg`
- `dashboards/facility-plan-viewer/data/plan_index.js`
- `dashboards/facility-plan-viewer/data/room_schedule.js`

## Adding more schools

1. Add CAD export (`cad_data/{facilityId}.js`) in JeffCo supporting documents.
2. Extend `scripts/build_adams_plan.py` (or add `build_plans.py`) to emit additional SVG + plan index entries.
3. Re-run the build script and commit the generated assets.

## Supabase (optional live schedule)

The viewer loads bundled `room_schedule.js` offline. When Supabase is reachable, it refreshes room metadata from `jeffco_room_schedule` filtered by `Facility_ID`.

Config: `dashboards/facility-plan-viewer/js/config.js`

## GitHub Pages

1. Push this repo to `main`.
2. Repo **Settings → Pages → Build and deployment → Source:** Deploy from branch `main`, folder `/ (root)`.
3. Site URL: `https://pe-k12-strategies.github.io/JeffersonCountyPS_Colorado/`

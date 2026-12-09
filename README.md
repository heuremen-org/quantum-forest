# Quantum Forest: Qubit Weather

The Qubit Weather app served at https://quantum-forest.org and https://quantumqubitforecast.com/weather. Labels only for now.

A project of heuremen.org, the non-profit branch: any proceeds are donated.

## Files
- `build_weather.py`: builds `dist/weather.json` and the page from the readout rounds and the Cepheus forecast window's public export, then the qubit pages and the cities.
- `window_weather.py`: reads the window's public export (`PUBLIC/weather_window.json`) and turns each completed fire into a round.
- `build_qubit_pages.py`: one page per qubit (`/q/<n>`).
- `build_city_weather.py`: one JSON per chip ("city"): IBM's published calibration now, the change since yesterday, and the frozen forecast slot.
- `weather_template.html`, `qubit_template.html`, `city_template.html`: the pages.
- `worker.js`: the Cloudflare worker that serves them. `wrangler.example.toml`: its config with placeholders.
- `qf_paths.example.py`: copy to `qf_paths.py` and point it at your copy of the data.
- `data/`: the published data the pages show (`weather.json`, `cities/*.json`).

## Where the data comes from
- Rigetti Cepheus-1-108Q readout: our own measurements on Amazon Braket.
- IBM chips: IBM's published calibration, as published, not our measurement.
- Forecast slot: a daily frozen forecast of IBM's next published value.

## License
See LICENSE.txt.

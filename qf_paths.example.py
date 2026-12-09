"""qf_paths.example.py: copy to qf_paths.py and point each path at your copy of the published data.
  FREEZER_ROUNDS   folder of readout rounds, one subfolder per round holding result.json
  WINDOW_DIR       folder holding PUBLIC/weather_window.json and the ruling note it was published under
  FREEZER_SUMMARY  summary JSON of the rounds (its words_note is shown on the page)
  IBM_PROPS        IBM's published calibration snapshots, <chip>/<YYYY-MM-DD>T<HH-MM-SS>Z.json
  REGIME_FREEZE    daily freezes, <YYYY-MM-DD>/FREEZE.json (the forecast slot)
  NAME_GATE        optional: a script whose RX list of regexes the page text must not match (leave '' to skip)"""
FREEZER_ROUNDS = 'data/rounds'
WINDOW_DIR = 'data/window'
FREEZER_SUMMARY = 'data/summary.json'
NAME_GATE = ''
IBM_PROPS = 'data/ibm_props'
REGIME_FREEZE = 'data/freezes'

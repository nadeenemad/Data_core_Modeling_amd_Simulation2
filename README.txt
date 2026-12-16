DataCore - Python Simulation Files

1) Install Python packages:
   python -m pip install -r requirements.txt

2) Run the SimPy basics demonstration:
   python simpy_basics.py

3) Generate Task 2.2 random samples and histograms:
   python random_generation.py

4) Run the baseline M/M/1 and M/M/3 simulations:
   python run_datacore.py

5) Run verification tests:
   python -m unittest -v test_simulation.py

6) Launch the DataCore Simulation Platform (Streamlit dashboard):
   streamlit run app.py
   (run it from this folder so the theme in .streamlit/config.toml is applied;
    then open http://localhost:8501 if the browser does not open by itself)

7) Run the GUI and dashboard tests:
   python -m unittest -v test_gui.py test_dashboard.py

Baseline values:
   lambda = 4 requests/minute
   mu = 6 requests/minute/server
   T = 1000 minutes
   c = 1 and 3
   seed = 42

Important modeling policy:
   Arrivals are generated only during [0, T]. At T, new arrivals stop.
   Requests that have already arrived are allowed to finish (drain period).
   Waiting/system time use all requests that arrived during [0, T].
   Queue length and utilization are measured over [0, T].
   Throughput counts completions during [0, T] divided by T.

Files:
   simpy_basics.py       Task 3.1
   arrival_process.py    Task 3.2
   simulation.py         Tasks 3.3 and 3.4
   metrics.py            Task 3.5
   test_simulation.py    Task 3.6
   random_generation.py  Task 2.2
   run_datacore.py       Runs baseline experiments and exports CSV files
   app.py                Streamlit platform: Overview, Configure, Simulation replay, Results,
                         Analytics, Insights, Export
   gui_analysis.py       Input validation and chart data for the GUI (calls run_simulation)
   dc_theme.py           Palette, icons, CSS
   dc_components.py      HTML pieces (header, KPI cards, queue diagram, insight cards)
   dc_charts.py          Plotly figures (all built from real simulation data)
   dc_replay.py          Rebuilds the system state over time from the request log (animation)
   dc_stats.py           Tallies and histograms of the request log
   dc_insights.py        Plain-language findings and theory-based what-if scenarios
   dc_report.py          CSV and printable HTML report export
   test_gui.py           Tests for the GUI layer and the app itself
   test_dashboard.py     Tests for the replay, statistics, insights and exports
   .streamlit/config.toml  Light theme (navy, violet, lavender)

Streamlit Cloud deployment: push this folder to GitHub, then in share.streamlit.io choose
the repository, branch and main file "app.py". requirements.txt is installed automatically.

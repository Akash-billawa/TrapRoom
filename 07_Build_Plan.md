# 7. Build plan

| Stage | Do this | Done when |
|---|---|---|
| 1 | Run the prototype on Linux or WSL | Bad sample flagged, clean sample passes |
| 2 | Build and test the Docker image | Same results with network off |
| 3 | Run the npm script steps | A `postinstall` sample is caught |
| 4 | Print JSON and keep event order | A file another program can read |
| 5 | Add the Streamlit page | One click gives a report |
| 6 | Write 5 to 6 samples and record results | A results table for your report |
| 7 | Report, slides and demo rehearsal | Demo works twice in a row |

## Suggested test samples
| Sample | Expected |
|---|---|
| Prints a message | No bad behaviour seen |
| Reads a decoy only | Review |
| Connects only | Review |
| Reads a decoy and connects | High risk |
| Same, from `postinstall` | High risk |
| Waits longer than 60 seconds | Incomplete run (shows a limit) |

If time is short, skip stage 5 and demo in the terminal.

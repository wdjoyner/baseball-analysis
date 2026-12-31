# The Mathematics of Baseball Errors

Second edition, version 2.0.0 — David Joyner.

This project contains a reproducible study of MLB fielding errors in
the 2023–2026 regular seasons, with statistical and graph-theoretic
analysis and a companion team reference supplement.

- [Publication and archival instructions](M5-PUBLICATION.md)
- [Release notes](RELEASE-NOTES.md)
- [GitHub releases](https://github.com/wdjoyner/baseball-analysis/releases)
- [Citation metadata](CITATION.cff)
- [Validated Python workflow](REFRESH.md)

The public release is subject to author approval; if the release page
does not yet contain v2.0.0, use the M5 publication instructions.
The original 2023 book remains available in this repository.

The information used here was obtained free of charge from and is
copyrighted by Retrosheet. Interested parties may contact Retrosheet
at 20 Sunset Rd., Newark, DE 19711.

## Compile the book from a fresh clone

The generated LaTeX tables, figures, macros and manifests for the
2023–2026 edition are committed in `publication/generated/`.
No Python analysis, Chadwick installation or data download is
required to compile the PDFs. PGFPlots 1.16 or newer is supported.

    cd publication
    pdflatex -interaction=nonstopmode -halt-on-error book.tex
    pdflatex -interaction=nonstopmode -halt-on-error book.tex
    pdflatex -interaction=nonstopmode -halt-on-error book.tex
    pdflatex -interaction=nonstopmode -halt-on-error book-team-supplement.tex
    pdflatex -interaction=nonstopmode -halt-on-error book-team-supplement.tex

Do not edit generated fragments manually. To regenerate from validated
data, move the existing generated directory aside first, or choose
a new output directory. The generators refuse to overwrite existing
outputs; CI regenerates from the pinned archives and compares the
result with the committed snapshot.

## Historical documentation

Baseball sabermetric functions, in python/sagemath (sagemath.org)

This file is intended to mine data from Retrosheet event files.

The earlier version of this code (2024) is on the `baseball` branch.
On `main`, the play-by-play engine (`convert_to_state`) follows the Retrosheet
event grammar, and is checked against the Chadwick tools for every play
from 1990 to 2025 (regular season and postseason: 83,228 games, about 6.6 million plays).


## Python workflow

For the Sage-free 2023–2026 error-analysis workflow, see [REFRESH.md](REFRESH.md). The original SageMath workflow below remains available.

## Getting the data

Retrosheet publishes each season's event files in the fall after the season
(the 2025 files came out on December 1, 2025): https://www.retrosheet.org/game.htm

The Chadwick Baseball Bureau keeps a copy on GitHub, which you can update with
`git pull`. To get just the seasons you want (the whole thing is large):

    git clone --filter=blob:none --sparse https://github.com/chadwickbureau/retrosheet
    cd retrosheet
    git sparse-checkout set seasons/2025

That gives a folder `seasons/2025` with the event files (2025BAL.EVA, 2025ATL.EVN, ...),
the postseason files (2025WS.EVE, ...), the rosters, TEAM2025, and the game log GL2025.TXT.

Tell the code where the event files are, in one of two ways:

* set the environment variable before starting Sage:
  `export RETROSHEET_DIR=/path/to/events/`
* or, after loading the file in Sage:
  `sage: retrosheet_directory = "/path/to/events/"`

The folder name should end in `events/`, since a few functions look for log files
in the folder above it. (If neither is set, the old defaults are used:
`/home/wdj/baseball/retrosheet-databases/events/` on Linux and
`/Users/davidjoyner/baseball/retrosheet-data/events/` on the Mac.)

Notes on recent seasons:

* From 2025 the Athletics (in Sacramento) have the Retrosheet code ATH instead of OAK.
  `mlb_team_names(season)` gives the 30 codes of a given season.
* The runner placed on 2nd base in extra innings (from 2020) comes from the radj
  records in the event files, so 7-inning games (2020-21) and the postseason
  (which has no such runner) are handled correctly.


## Error reports for a season

To create the log file for a report of the form (for example)
"Game states via Retrosheet: Errors in DET 2019 home games":

    sage: load("baseball_retrosheet.sage")
    sage: frequency_transitions_team_season(season = 2019, team="DET", post_season = False, save_game_files = True)
    sage: Errors_DET_2019 = errors_in_homegames(season = 2019, team = "DET", verbose=True)

The first command creates the folder `DET-home_2019` in the events folder (if needed)
and splits the season's event file into one file per game. It is safe to run it again.

To do this for every team at once, and save the output in files
(`errors-in-DET-2019-homegames_sage-log.txt`, ready to edit into a LaTeX file,
and `transitions-DET-2019-homegames.txt`) in the folder above the events folder:

    sage run_season.sage 2019            # all teams
    sage run_season.sage 2019 DET BAL    # some teams

All 30 teams of 2025 take about 30 seconds.


## Checking the code against Chadwick

The Chadwick tools (https://github.com/chadwickbureau/chadwick) compute the game
state before every play. `tests/check_against_chadwick.sage` compares them with
this code, play by play, for a whole season. Install Chadwick with

    brew install chadwick           # Mac (Homebrew)

or build it from source on Linux:

    git clone https://github.com/chadwickbureau/chadwick
    cd chadwick
    autoreconf -i && ./configure && make && sudo make install

Then, from the top of this repository:

    sage tests/check_against_chadwick.sage 2025 /path/to/events/
    sage tests/check_against_chadwick.sage 2025 /path/to/events/ --postseason

The events folder needs the TEAM2025 and roster (*.ROS) files that come with the
event files. When everything agrees it prints

     season 2025 (regular season): 2430 games, 189311 plays
     all plays agree with Chadwick in 2430 games; 0 games with a problem

and otherwise lists the first play in each game where the two disagree.
This is worth running on each new season, in case Retrosheet uses notation
the code hasn't seen before.


## Functions

* mlb_team_names(season = 2025)
* event_file_name(season = 2025, team = "BAL")
* baseball_states()
* baseball_state_graph()
* game_id_list(season = 2022, team="BAL")
* visiting_team_list(season = 2022, team="BAL")
* game_states_list(season = 2022, team="BAL")
* list_of_homegame_filenames(season = 2023, team = "BAL")
* homegame_list(season = 2022, team="BAL", post_season = False)
* list_last_inning_team_season(season = 2022, team="BAL", post_season = False)
* convert_to_state(current_game_state, play_record, season = 2022)
* parse_retrosheet_event(event_text)
* apply_retrosheet_event(bases, event_text)
* reset_state(cgs, season = 2022)
* separate_field_into_parts(field0)
* event_file_to_game_states(game_file)
* inning_ender(play_event, game_file)
* frequency_game_states(game_file, verbose=False)
* frequency_game_states_HT(game_file, verbose=False)
* frequency_game_states_VT(game_file, verbose=False)
* frequency_games_states(game_files, verbose=False)
* frequency_states_team_season(season = 2022, team="BAL", post_season = False) ##  WIP!!
* frequency_transition_states(game_file, verbose=False)
* inning_ender0(game_state, game_file) ## similar to inning_ender but different form of input
* frequency_transitions_states(game_files, verbose=False)
* frequency_transitions_team_season(season = 2022, team="BAL", post_season = False)
* save_game_event_log(game_outfile, master_file = "2023BAL.EVA", play_date = "202304080", post_season = False)
* how_many_calls_with_playerID_atbat(plyrid, games_file, play_call = "E", verbose=False)
* batter_during_call_list(games_file, play_call = "E")
* number_of_calls_per_batter(games_file, play_call = "E")
* retrosheet_game_scores(game_log_csv_file = "../gamelogs/gl2023.csv")
* scores_in_gamefiles(gamefiles)
* scores_match(data, L)
* innings_pitched_in_game(game_file, ptchr, verbose=False)
* starting_rosters(game_file, pos_list = [0,1,2,3,4,5,6,7,8,9,10], verbose=False)
* team_rosters(game_file, pos_list = [0,1,2,3,4,5,6,7,8,9], verbose=False)
* errors_in_homegames(season = 2023, team = "BAL", verbose = False)
* runs_per_play_ht_all(season = 2023, team = "BAL", verbose = False)
* count_states_in_game_file(game_file, team = "home", verbose=False)
* count_states_in_error_log(log_file, team = "home", verbose=False)

   ** Utilities **
* retrosheet_scoring_diagram_unrotated()
* print_ascii_baseball_diamond()
* print_baseball_diamond(current_game_state = [0,0,0,0,1,0,0,0])
* plot_baseball_diamond(current_game_state = [0,0,0,0,1,0,0,0], print_title=True, game_state = False)
* csv_lines_with_match(input_csv_file, search_txt)
* retrosheet_playerID(player_id)
* strip_list_last_char(word_with_quotes)
* extract_date(s)  
* sorted_filenames(dir)
* list_indices(x, L)
* is_p_num_p_in_string(s)
* game_with_play(games_file, play)
* matrix_team_ranking(M, confidence="False")
* runs_rank_homegames(team = "BAL", season = 2022)
* remove_all_zero_rows_and_columns(A)
* wins_rank_homegames(team = "BAL", season = 2022, verbose = False)

   ** Season driver (run_season.sage) **
* run_season(season, teams = None)

   ** Test (tests/check_against_chadwick.sage) **
* check_season(season, events_dir, postseason = False)

last modified 2026-11-16 by wdj

copyright David Joyner, 2024
modified BSD license, meaning:
 Redistribution and use in source and binary forms, with or without modification, 
 are permitted provided that the following conditions are met:
 * Redistributions of source code must retain the above copyright notice, this list of 
   conditions and the following disclaimer.
 * Redistributions in binary form must reproduce the above copyright notice, this list of 
   conditions and the following disclaimer in the documentation and/or other materials 
   provided with the distribution.
 * Neither the name of the copyright holder nor the names of its contributors may be used to 
   endorse or promote products derived from this software without specific prior written permission.
source: https://en.wikipedia.org/wiki/BSD_licenses

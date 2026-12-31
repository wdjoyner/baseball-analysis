# The Mathematics of Baseball Errors (second edition)

I've completed a revised edition of my book on the mathematical
analysis of baseball errors, covering the 2023–2026 MLB regular seasons.

The new edition is much shorter than the original, with a separate
team reference supplement and searchable data. It includes two
dedicated mathematical chapters, one on statistical analysis and
another on run expectancy, directed graphs, and Markov chains.

One question is whether the probability of an error depends on the
base-out configuration. In these data, an error play is more than
twice as likely with a lone runner on first as with empty bases.
The association persists when we restrict attention to batter or
contact events, though this is not a causal comparison of defensive
opportunities.

Another question is how much information is lost by representing an
inning using only its 24 base-out states. An interesting identity
shows that the fitted Markov expectancy at the initial state equals
the observed mean runs per completed half-inning, even when the
observed process need not itself be Markovian. State-visit averages
and fitted Markov expectancies need not agree.

The book and its supplement, together with reproducible Python and
LaTeX sources, are intended to be freely readable through the project
repository:

https://github.com/wdjoyner/baseball-analysis

I prepared this edition with AI assistance, including programming
and mathematical drafting by ChatGPT and referee feedback from Neon
and Fable. Many thanks to Retrosheet and Chadwick for making the
underlying baseball data and parsing tools available.

[Editorial note: publish this announcement only after the GitHub
release is public; replace the repository link with the public
release link and add the actual Zenodo DOI if available.]

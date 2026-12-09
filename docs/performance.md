# Performance and Optimization

## Optimization strategy

The application uses:

- Externalized Plotly JavaScript assets.
- Local scientific visualization libraries.
- Content-addressed molecular reference payloads.
- HTTP compression for eligible public responses.
- Static resource caching.
- Indexed database queries.
- Separate handling of restricted research responses.

## Final local HTTP benchmark

Results from the final Task 125 audit.

| Explorer | Repeat response (ms) | Identity (KiB) | Gzip transfer (KiB) |
|---|---:|---:|---:|
| Homepage | 224.9 | 51.1 | 10.3 |
| Gene Profile | 85.4 | 32.8 | 6.9 |
| Genome Explorer | 68.6 | 33.2 | 9.1 |
| Protein Explorer | 64.0 | 26.3 | 6.4 |
| Coordinate Mapper | 48.8 | 16.2 | 4.6 |
| Molecular 3D | 59.8 | 33.3 | 9.1 |
| Cancer Explorer | 75.9 | 63.6 | 6.5 |
| Disease Network | 38.5 | 75.2 | 16.0 |
| Results Dashboard | 120.4 | 57.6 | 8.4 |
| Reference Search API | 17.8 | 3.0 | 0.7 |

## Historical HTML payload comparison

| Explorer | Earlier HTML (KiB) | Final HTML (KiB) |
|---|---:|---:|
| Homepage | 4,753.9 | 51.1 |
| Results Dashboard | 4,760.3 | 57.6 |
| Molecular 3D | 1,048.1 | 33.3 |

The observed reductions reflect changes in the
HTML document payload.

Separately loaded JavaScript libraries and
molecular structure payloads are not included.

These figures must not be interpreted as total
first-page download reductions.

## Benchmark limitations

Measurements were collected through local
loopback HTTP requests.

Reference selection, hardware, cache state,
database load and network conditions may affect
response times.

Historical comparisons are indicative rather
than controlled experimental performance estimates.

Production deployment performance remains
to be evaluated.

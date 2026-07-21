# Public-release checklist

## Required before announcing the repository

- [x] Add the BSD 3-Clause software license.
- [ ] Confirm that every file in `dain/` may be redistributed publicly.
- [ ] Check sample files for station coordinates, serial numbers, operator
      details, or other sensitive metadata; replace them with a minimal,
      documented sample if necessary.
- [x] Confirm that exported timestamps are UTC and document this behavior.
- [ ] Run `python -m pytest` on every supported Python version.
- [ ] Test the README installation and usage instructions in a fresh virtual
      environment.
- [x] Remove `.DS_Store` from the current branch and ignore future copies.

## Recommended cleanup

- [ ] Rename the repository to `read-rdx` or `mp3000a-rdx-reader`; use the
      README status notice instead of a leading underscore.
- [ ] Move historical plotting scripts into `examples/` and replace hard-coded
      `/Users/reno/...` paths with command-line arguments.
- [x] Merge the useful behavior from duplicate ` (1).py` files, then remove
      them from the current branch.
- [ ] Decide whether the project should become an installable Python package;
      if so, add `pyproject.toml` and a stable import name.
- [ ] Add a GitHub Actions workflow for tests after the supported Python
      versions are chosen.
- [ ] Add a repository description and topics such as `microwave-radiometer`,
      `mp-3000a`, `atmospheric-science`, `pandas`, and `python`.
- [ ] Tag the first usable version as a pre-release, for example `v0.1.0`.

## Release decision

- [ ] Document which MP-3000A software/export versions have been tested.
- [ ] Document known record types and their scientific meaning from an
      authoritative source that may be cited or redistributed.
- [ ] Have at least one user test the reader with an independently produced
      export before calling the API stable.

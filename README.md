# Gilbson Val · Portfolio

[Portfolio](https://valg09.github.io/) · [Projects](https://valg09.github.io/projects.html) · [Certifications](https://valg09.github.io/certs.html) · [Workflow runs](https://github.com/valg09/valg09.github.io/actions)

Static HTML, CSS and JavaScript served by GitHub Pages. The site includes 15 project records. Résumé and GAP Lab invitation links open an email draft. The site has no form submission endpoint.

## Check a change locally

Use Python 3.10 or newer and Node.js. The checks use the standard library.

```sh
node --check site.js
python3 -m unittest discover -s tests -v
python3 scripts/check_site.py
```

After changing CSS or JavaScript, run `python3 scripts/check_site.py --refresh-assets` and commit the updated HTML. The check compares the version on every local stylesheet and script URL with its file contents.

## Inspect the release

Use a new output directory for each build.

```sh
python3 scripts/check_site.py --output dist
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [localhost](http://127.0.0.1:8000/). Check the menu on a narrow screen, the project disclosures with Enter and Escape, the certification screenshots and the privacy dialog. Open a featured project, return to its card and repeat from Projects. The same record should return to the correct starting point.

## Publishing

[Portfolio checks](.github/workflows/portfolio.yml) run on pull requests and pushes to main. The verification job stages only the files in [the public file list](scripts/check_site.py). The branch-based Pages publisher uses [the site exclusions](_config.yml) separately. Keep private files out of the repository.

Before merging, review the changes and confirm that verification passed on the current commit. After merging, check the Pages run for the resulting main commit. To roll back, revert the merge on a new branch and submit the revert through the same checks.

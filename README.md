# Gilbson Val · Portfolio

[Portfolio](https://valg09.github.io/) · [Projects](https://valg09.github.io/projects.html) · [Certifications](https://valg09.github.io/certs.html) · [Workflow runs](https://github.com/valg09/valg09.github.io/actions)

[Release history](CHANGELOG.md) · [Portfolio Website project](https://valg09.github.io/project-s3-portfolio.html)

I build and maintain this site with HTML, CSS and JavaScript on GitHub Pages. The site includes 15 project records. Résumé and GAP Lab invitation links open an email draft. The site has no form submission endpoint.

## Check a change locally

Use Python 3.10 or newer and Node.js. The checks use the standard library.

```sh
node --check site.js
python3 -m unittest discover -s tests -v
python3 scripts/check_site.py
```

After changing CSS, JavaScript or a gallery image, run `python3 scripts/check_site.py --refresh-assets` and commit the updated HTML. The check compares the version on each local stylesheet, script and screenshot URL with its file contents.

## Inspect the release

Use a new output directory for each build.

```sh
python3 scripts/check_site.py --output dist
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [localhost](http://127.0.0.1:8000/). Check the mobile menu and follow Contact to the homepage panel. Confirm the address stays visible without clipboard access. Switch between project cards with Enter, including across categories, then press Escape. Only one project should stay open at a time. Follow the AWS link from Skills to the static re/Start text on Certifications. Check all seven GAP Lab views below the homepage projects and on The Cloud Skills Workshop page. Compare captions and test arrow keys, zoom and Escape. Check the separate Shortlist Studio gallery on its project page. Keep real account details and study results out of screenshots. Open a featured project, return to its card and repeat from Projects. The same record should return to the correct starting point.

## Publishing

[Portfolio checks](.github/workflows/portfolio.yml) run on pull requests and pushes to main. The verification job stages only the files in [the public file list](scripts/check_site.py). The branch-based Pages publisher uses [the site exclusions](_config.yml) separately. Keep private files out of the repository.

### Versioned releases

1. Update `VERSION` in the site checks, the public footers and [the change log](CHANGELOG.md) together. Review the staged site and the Git diff before pushing a branch. The public repository itself must contain no private drafts, personal documents, credentials or app data.
2. Open a pull request. Check the current head revision and the read-only verification run before merging.
3. For a release, use a squash title of `Release portfolio vX.Y` with the matching version. The GitHub pull request number may follow in parentheses. Ordinary merges do not create releases.
4. Confirm the Pages deployment for that commit. The release job compares the live homepage and portfolio entry with the tested files, checks that main has not moved and creates a GitHub release for that commit. Only the release job can write repository contents. It runs without checking out the repository and leaves existing tags untouched.
5. For rollback, revert the merge on a new branch, run the same checks, and confirm the restored Pages deployment. Issue a new version for any subsequent fix. Keep earlier tags intact.

## Planned AWS work

I plan to keep the frontend static, put the files in a private Amazon S3 bucket and use [CloudFront origin access control](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) with HTTPS. The backend will be separate from S3.

The first API features I plan to build are private review of résumé requests and expiring GAP Lab invitations. I will keep résumé delivery manual. The design calls for server-side validation, rate limits, authenticated dashboard access and minimal request data. The current site only opens email drafts.

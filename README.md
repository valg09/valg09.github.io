# Gilbson Val · Portfolio

I built this portfolio with HTML, CSS and JavaScript to show my work in IT support, cloud operations and infrastructure. I use Git to review changes and GitHub Pages to publish the site. This revision adds an Experience page and a catalog of 15 projects with six detailed overviews.

[Public site](https://valg09.github.io/) · [Portfolio upgrade in PR #20](https://github.com/valg09/valg09.github.io/pull/20) · [Successful GitHub Pages run for 1674501](https://github.com/valg09/valg09.github.io/actions/runs/37507768018)

## A bug that a link checker would miss

A visitor could open Ubuntu Server from Writing, click the return link and end up in Projects. Both destinations existed. The error was the destination the link chose.

Each overview now has a return path for each entry point. Plain HTML links give a visitor a way back without JavaScript. The script uses browser history when it can identify the original visit, so the visitor can return to the same tile and keep their filter. One regression test deliberately substitutes a real link to the wrong page to prove the check catches that mistake.

[Navigation code](site.js) · [Checks](scripts/check_site.py) · [Test cases](tests/test_site.py) · [Project write-up](project-s3-portfolio.html)

## Local checks

Use Python 3.10 or newer and Node.js. The checks use the standard library. Run these commands from the repository root. On Windows, use `py -3` in place of `python3` if needed.

```sh
node --check site.js
python3 -m unittest discover -s tests -v
python3 scripts/check_site.py
```

To make a release candidate, choose a fresh output folder. The command stages only the files listed in `PUBLIC_FILES` and validates the copy. It rejects an existing destination to prevent stale files from entering the release.

```sh
python3 scripts/check_site.py --output dist
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [the local site](http://127.0.0.1:8000/) and try Writing → Ubuntu Server → Back to Writing. Then select **With overviews** on Projects, open a card, and return to the list. The six-card filter should still be selected.

## Release acceptance

The release checks cover 100 internal links across the site, including recovery links on the 404 page. They also verify the 12 project return paths, the active and inactive card counts, accessible names, local assets, referrer rules and the Content Security Policy. The 15 regression tests include failures that should stop a release.

Before merging, use a keyboard to skip navigation, open a tile and return to the original control. Check narrow layouts at 320 and 375 CSS pixels, reduced motion, the full skills list and the contact links. After deployment, match the successful Pages run to the merged commit and confirm the HTTPS homepage, project links, legacy résumé redirect and missing-page recovery.

## Release design

The site uses GitHub Pages publishing from the main branch. The [verification workflow](.github/workflows/portfolio.yml) checks pull requests and pushes. It also includes a separate release job for a future switch to artifact-based publishing. The current branch publisher operates independently of that job. [Run history](https://github.com/valg09/valg09.github.io/actions)

| Trigger | Behavior of the verification workflow |
| --- | --- |
| Pull request to `main` | Check JavaScript, run regression tests and stage the site with read-only repository access. |
| Push to `main` | Run the checks. Release only when the repository variable `PAGES_AUTO_DEPLOY` is `true`. |
| Manual run from `main` | Run the checks and deploy the resulting Pages artifact on success. |

The deployment job receives Pages and identity-token write permissions. Only that job can request deployment. It consumes the artifact from the verification job and queues releases through a single concurrency group. Each action is pinned to a commit.

To make passing checks a merge requirement, add **Verify portfolio** to the rules for `main`. To switch to artifact-based releases, select **GitHub Actions** as the Pages publishing source. Test a manual release from `main` before enabling automatic releases. Branch rules and the current Pages publishing source are repository settings. The workflow file alone does not change them. To roll back a release, revert the faulty change on a review branch and release the verified revert.

[GitHub Pages publishing sources](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## Planned work

1. **Static AWS hosting.** Reuse the verified release directory with a private S3 bucket and CloudFront Origin Access Control. Check that CloudFront serves the site over HTTPS and that direct anonymous requests to S3 fail. Use a scoped deployment role with short-lived credentials.
2. **Editable project milestones.** Keep public pages readable as static files and add a server API with authenticated editing, validation and revision history. Test that visitors can read published milestones and only the owner can change them.

[AWS origin access guidance](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) · [GitHub OIDC with AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)

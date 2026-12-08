# Gilbson Val | Portfolio

A static, multi-page portfolio for cloud operations, IT support and infrastructure. The existing GitHub Pages paths (`index.html`, `resume.html`, `projects.html`, and `blog.html`) are retained. This branch is a review draft.

## Update content

- `data/profile.json`: public bio, skills, certifications, work history, and education.
- `data/projects.json`: projects approved for the public portfolio. This file deliberately starts empty while Gilbson chooses what to feature.
- `src/style.css`: shared presentation.

Everything committed to this public repository or published as a website is public, even if it is not linked in the navigation. Never add credentials, personal application records, private customer data, or other sensitive content here. An item in `projects.json` has `title`, `status` (`In progress`, `Planned`, `Completed`, or `On hold`), `summary`, an optional list of `tools`, and an optional `https` `url`. Only include verified capabilities and statuses.

Build a clean, portable output with Python 3:

```sh
python3 scripts/build_site.py
python3 -m unittest discover -s tests -v
```

Open `dist/index.html` or run `python3 -m http.server --directory dist` for a local preview. The build needs no external packages and generates ordinary HTML; there is no server, database, runtime API, visitor tracking, login, or secret storage. To update GitHub Pages after review, run `python3 scripts/build_site.py --output .`, review the generated files and commit the relevant changes. Test all pages before publishing.

## Review before publishing

- Select which projects and details can be public; confirm each status.
- Confirm the current status of CompTIA A+ and AWS Solutions Architect Associate before adding them. They are intentionally not listed as earned or in progress here. AWS Cloud Practitioner and CompTIA ITF+ are the two shown, based on the supplied source.
- Review all personal details and professional claims, especially the public phone number, work dates, and metrics.
- The existing Medium profile URL is used; the previous blog placeholder URL was removed.

## Future AWS hosting

`infra/portfolio-cloudformation.json` is a **draft** for a private, versioned S3 bucket and a CloudFront distribution using signed origin access control, HTTPS redirection, and response security headers. It provisions the default CloudFront domain only. It has not been deployed or validated against a live AWS account. CloudFront and S3 can incur charges. A custom domain needs a separate certificate/DNS setup, and any future authenticated or dynamic feature requires a separate backend with its own security design. Never put secrets in static files.

When ready, validate the template with current AWS tooling, review the generated resource changes and costs, deploy to a separate stack, sync only `dist/`, and verify the bucket is not publicly accessible, HTTPS/headers work, every page loads, and no private files were uploaded. Refresh CloudFront's cache after updates as appropriate. The bucket has retention enabled; deleting the stack will not delete its contents. Do not use the S3 website endpoint with OAC.

AWS references: [Restrict access to an S3 origin](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html), [S3 access management](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-management.html), and [AWS secure static website guidance](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/getting-started-secure-static-website-cloudformation-template.html).

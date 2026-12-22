# Security validation report

## Executed and passed

- Registration hashes password material with Argon2; login sets an HttpOnly access cookie.
- Password API boundary now rejects 14 characters and accepts 15; frontend form uses the same minimum.
- Duplicate registration, invalid credentials, tampered token, unauthenticated protected routes, logout and CSRF denial are covered by pytest.
- Cross-user result and download access is denied; execution history is scoped to the authenticated user.
- Execution deletion requires CSRF and ownership; one user's delete request cannot remove another user's run.
- Playwright verified the browser sends the CSRF-protected delete request through the explicit CORS policy and authenticated session.
- Upload extension/size checks, custom table handling, safe SQL identifiers, sanitized unavailable-database response, and ownership-bound file paths are exercised in code and tests.
- Destination data is inserted with SQLAlchemy parameterized expressions. No arbitrary SQL endpoint exists.

## Not executed / limitations

- No dedicated browser XSS/CSV formula-injection audit, automated path-traversal fuzzing, oversized HTTP stress test, or penetration test was run.
- Cookie `Secure` is environment-configured and defaults off for local HTTP; HTTPS deployment must set it true.
- Login throttling is process-local. Stateless JWT logout clears browser cookies but cannot revoke a copied access token until expiration (45 minutes maximum).
- Secret rotation, dependency vulnerability scanning, and deployment hardening were not performed.

Assessment: appropriate for a local internship MVP with the stated limitations; not production-ready for public exposure.

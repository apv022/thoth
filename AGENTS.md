# Bibliotheca Solis

Read [ADAPTERS.md](ADAPTERS.md) before changing catalog integrations. Follow the existing contracts and update the coverage matrix in the same change.

* Keep public search a browser client. Providers maintain indexes, host files and handle transfers. Use fixed provider-supported interfaces with documented access flags. Store no site secrets, query logs or book files in the package.
* Preserve the separate Sol reader, existing identifiers, paired policy, local catalog and reading state. Test with disposable profiles. Keep personal caching opt-in, bounded and metadata-only.
* Reuse the operator peer contract where possible. An announcement can identify a candidate. Only an operator can enable the endpoint. Ordinary search needs no relay or identity.
* Run the [adapter checks](ADAPTERS.md#checks) and exercise the extracted ZIP before publishing changes. Keep test data separate from real results. Distinguish live provider checks from fixtures in reports.

# Part 8 external data review

Checked 2026-11-01. External data was reviewed for canine images, visible-sign relevance,
provenance, licensing, and suitability for this project's observation-only contract.

## Candidate sources

- [Mendeley canine skin dataset](https://data.mendeley.com/datasets/5dbht54kw7/1): 95
  consented pet dogs, including healthy dogs and three diagnosed dermatosis categories,
  under CC BY 4.0. It is a useful raw candidate, but its labels are disease/diagnosis
  classes rather than neutral visible-sign annotations. It requires re-annotation and
  reviewer approval before it can enter the Part 8 frozen manifest.
- [VetDerm dataset card](https://huggingface.co/datasets/shrayyyy/vet-derm-dataset): a
  207 MB Apache-2.0 derivative with six disease classes and a healthy class. The card says
  it is based on another dataset and its hosted viewer currently cannot parse the published
  split, so image-level provenance and annotation quality are not sufficient for approval.
- [Canine lesion study](https://doi.org/10.1111/vde.70083): reports veterinary-surgeon
  labels for erythema, lichenification, alopecia, and erosion/ulcer, with large lesion-level
  counts and consented clinical collection. The study is strong evidence for an annotation
  protocol, but the underlying image collection is not included in this repository and no
  approved download was available during this review.
- [Roboflow pet-diseases segmentation dataset](https://universe.roboflow.com/vision-project-ist5n/pet-diseases):
  the public card reports 2,532 images, 51 segmentation classes, and CC BY 4.0. Some
  classes resemble the project's visible signs (fur loss, redness, wounds, discharge),
  but many are diagnoses or disease-specific categories, the project description and
  subject provenance are incomplete, and the download endpoint was protected by a
  Cloudflare browser challenge during this review. It therefore needs an archive,
  provenance audit, label remapping review, and fresh annotation approval before use.
- [AI-Hub companion-animal skin disease dataset](https://aihub.or.kr/aihubdata/data/view.do?aihubDataSe=data&currMenu=511&dataSetSn=561&topMenu=):
  the public Korean metadata reports more than 500,000 pet images and symptom-level
  positive/negative groups for findings such as scaling, crusting, alopecia-like changes,
  erosion/ulcer, and masses. This is the closest public lead found in the broader search,
  but access is controlled, the metadata is not an approved archive for this project, and
  the required license/consent, subject-group, privacy, and annotation-review records are
  not available here. It remains a procurement/access request rather than an imported
  dataset.

The Mendeley archive was downloaded for direct inspection. It contains 95 dog folders
and 951 JPEG images, but `image_label.txt` labels only 62 dog folders and supplies
disease categories rather than visible-sign annotations. The full audit is in
`docs/PART8_MENDELEY_REANNOTATION.md`; it is queued for human re-annotation and is not
treated as an approved manifest.

## Decision

The repository does not import or relabel any of these sources as an approved health
manifest. Diagnosis labels cannot be silently transformed into visible observations. Part
8 tooling is complete and now rejects diagnostic/treatment wording in annotation notes, but
the external collection/re-annotation/reviewer-signoff gate remains open. Until it closes,
the Part 9 health predictor must abstain and no health accuracy metric may be claimed.

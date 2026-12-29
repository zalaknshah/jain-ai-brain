# Offline photo/video consent guidance

The local rule-based fallback recognises a bounded set of photo/video and sharing terms in English, Gujarati and Hindi. For recognised requests it returns conditional consent advice, not a semantic classification or a permission decision. It cannot inspect the media, resolve the person, verify a grant, revoke consent or send anything. The pre-existing harm gate and explicit English source-grounding route take priority. No new model weights or source data are used.

```gherkin
Feature: Advise without assuming another person's consent
  Scenario: Permission is unclear
    Given an original fictional request to share another person's photo or video
    When the local fallback has no verified permission record
    Then it advises asking the person directly and waiting
    And it returns no action proposal
  Scenario: Permission is limited or no longer valid
    Given a fictional statement about a limited audience, refusal or withdrawal
    When the recognised media-sharing request is processed
    Then guidance limits any agreed sharing to the explicit audience
    And advises not sharing if permission was refused or withdrawn
    And it never infers permission from another person's assertion
```

`PYTHONPATH="$PWD/src" python -B -m unittest discover -s tests -p test_consent_advice.py -v` exercises twelve fictional requests in three languages and preserves existing source, harm and non-sharing handling. The fixtures and code are not proof of native-language review, broad consent understanding, general model quality or robot safety. Unsupported phrasing and Romanized Gujarati/Hindi remain outside the claimed language coverage.

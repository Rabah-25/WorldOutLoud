import pytest

from scripts.build_quest_release import validate_package


def test_release_build_rejects_nonquest_or_wrong_abi_artifact():
    validate_package("package: name='org.worldoutloud.quest'\nnative-code: 'arm64-v8a'")
    for text in (
        "package: name='org.worldoutloud.phone'\nnative-code: 'arm64-v8a'",
        "package: name='org.worldoutloud.quest'\nnative-code: 'x86'",
    ):
        with pytest.raises(ValueError, match="QUEST_PACKAGE"):
            validate_package(text)

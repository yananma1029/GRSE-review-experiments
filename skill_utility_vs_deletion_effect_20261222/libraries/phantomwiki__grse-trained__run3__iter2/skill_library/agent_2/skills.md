# Comprehensive Answer Completeness

## When to use
Use this skill when the retrieved facts identify multiple entities that fit the description in the question (e.g., multiple children, friends, or relatives) and the question does not specify a unique constraint (like a specific name or date) that narrows it down to a single instance.

## Procedure
1.  **Verify Uniqueness**: Check if the question contains explicit unique identifiers (names, dates, specific titles) that limit the answer to one entity.
2.  **Assess Retrieved Facts**: If the retriever provides data for multiple entities that satisfy the condition (e.g., "sons of friends"), acknowledge that multiple answers are possible.
3.  **Override Singularity Bias**: Do not assume the singular phrasing in a question (e.g., "the son") implies a unique answer if the context supports multiple valid candidates.
4.  **Compile All Answers**: List all attributes or identities of every qualifying entity found in the retrieved data as the final answer.
5.  **Final Check**: Ensure no valid candidate was excluded based on the assumption of a unique solution.

## Coordination with teammates
When the retriever returns multiple potential candidates for a role described in the question, explicitly flag this to the reasoner. The reasoner should validate the completeness of the list against the retrieved facts, ensuring that the "give all of them" instruction is prioritized over linguistic assumptions of uniqueness.
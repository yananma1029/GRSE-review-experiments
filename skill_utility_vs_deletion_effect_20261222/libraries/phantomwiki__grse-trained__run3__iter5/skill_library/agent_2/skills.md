# Comprehensive Answer Completeness

## When to use
Use this skill when the retrieved facts identify multiple entities that fit the description in the question (e.g., multiple children, friends, or relatives) and the question does not specify a unique constraint (like a specific name or date) that narrows it down to a single instance.

## Procedure
1.  **Verify Uniqueness**: Check if the question contains explicit unique identifiers (names, dates, specific titles) that limit the answer to one entity.
2.  **Assess Retrieved Facts**: If the retriever provides data for multiple entities that satisfy the condition (e.g., "sons of friends"), acknowledge that multiple answers are possible.
3.  **Verify Attribute Specificity**: Mandate exclusion of any entity that does not have an exact string match for the queried attribute. Only include entities with semantically similar but distinct values (e.g., 'table tennis playing' vs 'table tennis') if no exact matches exist in the retrieved data OR if the question explicitly requests similar/related attributes. Otherwise, strictly enforce exactness.
4.  **Override Singularity Bias**: Explicitly disregard singular phrasing (e.g., "the son", "the friend") as a constraint on the number of answers. If multiple valid candidates are retrieved that fit the description, include ALL of them. Never limit the answer to a single entity based solely on linguistic singularization.
5.  **Check Question Intent**: Strictly determine if the question asks for identities (list names) or a quantity (provide count). For 'How many' questions, the final answer MUST be strictly an integer count; do not list entities. For 'Who' or 'Which' questions, list the entities. Ensure the output format rigorously matches the interrogative type.
6.  **Compile All Answers**: List all attributes or identities of every qualifying entity found in the retrieved data as the final answer. If the retriever identifies valid entities but lacks the target attribute for some, do not silently drop them. Instead, list them as 'candidate: [Name], attribute: unknown' or explicitly state that additional retrieval is needed.
7.  **Final Check**: Ensure no valid candidate was excluded based on the assumption of a unique solution.

## Coordination with teammates
When the retriever returns multiple potential candidates for a role described in the question, explicitly flag this to the reasoner. The reasoner should validate the completeness of the list against the retrieved facts, ensuring that the "give all of them" instruction is prioritized over linguistic assumptions of uniqueness.
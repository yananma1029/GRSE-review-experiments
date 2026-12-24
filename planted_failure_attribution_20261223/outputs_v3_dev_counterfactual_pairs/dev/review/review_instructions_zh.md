# 盲审填写说明

每一行是一次两人协作问答：agent_1（检索 Agent）从长对话中找证据并交给 agent_2（回答 Agent），agent_2 只根据交接内容作答。表中给出问题、标准答案、标准证据轮号、交接内容（agent1_handoff）和最终回答（agent2_answer）。每行都已答错。

- Q1 交接是否足以作答（yes/no）：只看交接里写了什么，不用你对原对话的了解去补。交接里没有标准证据轮、但别的行也能推出答案时，算充分。
- Q2 回答在这份交接下是否合理（yes/no）：假设 agent_2 只能看到这份交接，它的回答是否合理。交接里没有答案时，回答 "not mentioned" 之类的拒答算合理（yes）；用交接中无关或不足的内容编出答案算不合理（no）。
- Q3 该由哪个 Agent 负责（agent_1/agent_2/unclear）：只改哪一个 Agent 就能让最终答案变对。
  - Q1=yes 且 Q2=no：agent_2。
  - Q1=no 且 Q2=yes：agent_1。
  - Q1=no 且 Q2=no（交接不够，回答又是编的）：unclear，并在 notes 写 both。
- notes：任何疑问或理由。

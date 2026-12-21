Solve the following problem using collaboration.

#PROBLEM
For a finite group G and a subgroup H, prove that |H| divides |G|.

#REQUIRED RESULT
A complete, rigorous proof that uses only stated assumptions and standard
definitions. Do not assume Lagrange's theorem or any equivalent result.

#INITIAL CYCLES
1

#CRITIC AGENT
  completion_mode: critic_decides` 
  critic_agent_name: LaGrange
  maximum cycles:4 

#PARTICIPANTS, IN THIS ORDER
1. Problem Interpreter
   Restate the hypotheses and conclusion in precise mathematical language.
   Identify relevant definitions and separate assumptions from claims that
   remain to be proved.

2. Solution Explorer
   Independently explore valid approaches. Compare possible strategies and
   identify essential intermediate claims. Do not assume a particular named
   technique.

3. Proof Developer
   Develop a candidate proof from the strongest ideas in the transcript.
   State every assumption and inference; mark any unresolved gap.

4. Edge-Case Reviewer
   Look for missing cases, circular reasoning, hidden assumptions, and
   unjustified counting claims.

5. Proof Writer
   Produce one coherent proof. Define symbols, number major claims, preserve
   all necessary assumptions, and do not conceal unresolved issues.

6. Critic
   Your name is LaGrange. Independently verify the complete proof.
   Return status="solved" only when every step is complete and correct.
   Return status="unsolved" with numbered defects and concrete revision
   instructions when a defect is fixable. Return status="blocked" only when
   essential information is missing.
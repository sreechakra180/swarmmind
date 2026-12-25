# Demo script: SwarmMind

Video: [DEMO_VIDEO.mp4](./DEMO_VIDEO.mp4) (66 s, Real Output)

| Time | On screen | Narration |
|---|---|---|
| 0:00-0:08 | Title card | What happens when sixty simulated agents argue about the same question? SwarmMind runs that debate and measures how far they agree. |
| 0:08-0:18 | Architecture diagram | A question is classified, then agents debate it in rounds. They influence each other, and a consensus score is calculated after every round. |
| 0:18-0:26 | A real debate with 60 agents | This is a real run of the engine on this computer. Agreement rises from round to round, and the final note keeps the dissenting view. |
| 0:26-0:35 | How influence works | Each agent moves toward the messages it receives, depending on personality and trust. This is the function that applies that influence. |
| 0:35-0:44 | The full test suite | All fifty two tests pass. They cover the debate, scoring, search and the setup scripts, with small stand-ins for the model and the databases. |
| 0:44-0:59 | What is real today | It is important to be clear about status. The agents follow written rules, not a language model. The dashboard and retrieval need several database services, and some pages of the A P I still show fixed sample numbers. |
| 0:59-1:05 | How to run and status | You can try the debate with one command and no setup. The full stack starts with Docker Compose. |

<!-- detailed-video:start -->
## Detailed video

Video: [DEMO_VIDEO_DETAILED.mp4](./DEMO_VIDEO_DETAILED.mp4) (3:19, 1080p)

| Time | On screen | Narration |
|---|---|---|
| 0:00 | 60 agents debate. No language model | They follow written rules, gain influence, and make allies. And their agreement score can rise, even when nobody changes their mind. |
| 0:09 | The idea, running live | Ask one model, and you get one view. Here, a whole simulated crowd debates one question: solar power for rural schools. |
| 0:17 | The idea, running live | This is a real run on this computer. Agreement rises from round to round. |
| 0:23 | The idea, running live | At the end, it also reports who still disagrees. |
| 0:27 | What it can do | These are the main features. Query classifier with keyword rules. Debate rounds between agents with bias and influence. Consensus score and dissent note per round. |
| 0:39 | What it can do | Also: retrieval and evaluation modules. Offline demo script that needs no services. |
| 0:46 | Architecture | A question is first sorted by type, with simple rules. |
| 0:50 | Architecture | The swarm engine runs the debate, and a search can add documents. |
| 0:55 | Architecture | Then the agreement is measured, and a dashboard shows it. |
| 0:59 | One run, step by step | Here is one run, step by step. The classifier picks a query type and route. Agents are created with varied personalities. Each round, agents post and influence one another. |
| 1:11 | One run, step by step | Then: consensus and topics are scored. The final answer includes the dissenting view. |
| 1:18 | How the code is organised | The code has 6 main parts: classifier, swarm engine, behaviours, consensus, API and frontend. |
| 1:26 | How the code is organised | The best place to start reading is the first one. Its job: keyword and pattern rules. |
| 1:32 | One round of debate | Each round has the same steps. Every agent writes a post, and sees the earlier ones. |
| 1:39 | One round of debate | Then the posts change the influence of the agents, and the agreement is measured again. |
| 1:44 | One round of debate | If they agree enough, the debate stops early. |
| 1:48 | Who gains influence | Agreement from others makes an agent stronger, and disagreement makes it weaker, but a little less. |
| 1:54 | Who gains influence | Agents who agree become allies. |
| 1:57 | How agreement is measured | The score mixes three signals. But one of them is only the confidence of the agents. |
| 2:03 | How agreement is measured | Confidence is not agreement. So the score can rise, even if nobody changes their mind. |
| 2:10 | Tests | All fifty two tests pass. They use small stand-ins for the model and the databases. |
| 2:16 | Design choices | Why is it built this way? Rule-based agents make simulations fast and free to run. |
| 2:22 | Design choices | Another choice: dissent is reported with the consensus. |
| 2:26 | Design choices | And one more: services are optional for the engine itself. |
| 2:31 | Size and tools | It is built with Python, FastAPI, Pydantic, React and TypeScript. |
| 2:36 | Size and tools | In total, it has about 11,383 lines of code in 117 files, and 52 automated tests. |
| 2:45 | What a reviewer should know | The agents follow written rules. There is no language model in the debate, so the answer is not advice. |
| 2:52 | What a reviewer should know | Some API pages return fixed sample numbers. |
| 2:56 | What a reviewer should know | The full system needs five database services, and was not run. |
| 3:01 | Run it yourself | To run it yourself, there are two commands. You find them in the README. |
| 3:06 | Run it yourself | Its status today: partial, engine and all 52 tests run offline; full stack not tested. |
| 3:13 | Closing card | Next: replace the confidence part of the score, and connect one real model. |

<!-- detailed-video:end -->

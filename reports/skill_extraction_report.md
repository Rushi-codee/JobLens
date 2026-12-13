# Skill Extraction Report — JobLens (Phase 3)

- **Total Unique Jobs Processed:** 96,659
- **Jobs with >= 1 Extracted Skill:** 80,402 (83.18%)
- **Total Deduplicated Job-Skill Edges:** 314,729
- **Unique Canonical Skills Observed:** 70 / 70 in taxonomy

## Match Source Breakdown
- `tagsAndSkills+jobDescription`: 80,670
- `tagsAndSkills` only: 99,366
- `jobDescription` only: 134,693

## Top 25 Most Frequently Observed Skills (Naukri Historical Snapshot)

| Rank | Skill | Job Postings | % of Unique Jobs |
|---|---|---|---|
| 1 | JavaScript | 22,716 | 23.5% |
| 2 | SQL | 18,212 | 18.84% |
| 3 | Agile | 16,079 | 16.63% |
| 4 | HTML | 15,937 | 16.49% |
| 5 | Java | 15,394 | 15.93% |
| 6 | Python | 14,152 | 14.64% |
| 7 | CSS | 13,687 | 14.16% |
| 8 | Git | 12,288 | 12.71% |
| 9 | MySQL | 9,944 | 10.29% |
| 10 | AWS | 9,711 | 10.05% |
| 11 | PHP | 8,754 | 9.06% |
| 12 | Linux | 8,691 | 8.99% |
| 13 | Azure | 8,024 | 8.3% |
| 14 | .NET | 7,331 | 7.58% |
| 15 | React | 7,125 | 7.37% |
| 16 | C# | 6,616 | 6.84% |
| 17 | C++ | 6,111 | 6.32% |
| 18 | REST APIs | 6,043 | 6.25% |
| 19 | C | 5,924 | 6.13% |
| 20 | Oracle | 5,641 | 5.84% |
| 21 | Angular | 5,641 | 5.84% |
| 22 | Machine Learning | 5,452 | 5.64% |
| 23 | Kubernetes | 4,653 | 4.81% |
| 24 | Microservices | 4,396 | 4.55% |
| 25 | Docker | 4,186 | 4.33% |

## Sample Traceable Extractions

- **Job `221224001677` (Software Engineer /Developer /Programmer)** — Tags: `Version Control,SDLC Life Cycle,Html/Css,Agile Framework,Jasmine,Spring Mvc,SVN,al`
  - `HTML` (tagsAndSkills: `tag:Html`)
  - `CSS` (tagsAndSkills: `tag:Css`)
  - `Spring Boot` (tagsAndSkills+jobDescription: `tag:Spring Mvc; desc:Spring MVC`)
  - `Agile` (tagsAndSkills: `tag:Agile`)
- **Job `231224501495` (Software Engineer (.NET))** — Tags: `TCP,Backend,GIT,Coding,MySQL,HTML,HTTP,DBMS`
  - `HTML` (tagsAndSkills: `tag:HTML`)
  - `MySQL` (tagsAndSkills: `tag:MySQL`)
  - `Git` (tagsAndSkills: `tag:GIT`)
- **Job `161224002555` (Software Engineer, developer / Programmer, 2024 graduate Can also appl)** — Tags: `testing,Software,Software Programming,python,java,Software Engineering,linux,Mobile Testing`
  - `Python` (tagsAndSkills: `tag:python`)
  - `Java` (tagsAndSkills: `tag:java`)
  - `Linux` (tagsAndSkills: `tag:linux`)
- **Job `241224901057` (Software Engineer)** — Tags: `container,golang,redis,nosql,distributed cache,kubernetes,rest,performance testing`
  - `Go` (tagsAndSkills: `tag:golang`)
  - `Redis` (tagsAndSkills: `tag:redis`)
  - `Kubernetes` (tagsAndSkills: `tag:kubernetes`)
  - `Agile` (jobDescription: `desc:agile`)
- **Job `231224500732` (Software Engineer)** — Tags: `Unix,Hibernate,Automation,Tomcat,MS SQL,Linux,Db2,MySQL`
  - `Java` (jobDescription: `desc:Java`)
  - `React` (jobDescription: `desc:REACT`)
  - `SQL` (tagsAndSkills+jobDescription: `tag:SQL; desc:SQL`)
  - `PostgreSQL` (jobDescription: `desc:Postgresql`)
  - `MySQL` (tagsAndSkills+jobDescription: `tag:MySQL; desc:MySQL`)
  - `Oracle` (jobDescription: `desc:Oracle`)

## Safeguards & Known Limitations
- Word/symbol boundaries (`(?<![A-Za-z0-9_+#.])...(?![A-Za-z0-9_+#.])`) prevent substring false positives (e.g. `Java` inside `JavaScript`).
- Short skills (`R`, `C`, `Go`, `AI`) require case-sensitive / context-checked matching in prose or exact token matching in `tagsAndSkills`.
- Extraction is limited to the configured taxonomy in `data/skill_taxonomy.json` and measures *mentioned* skills, not verified hiring requirements.

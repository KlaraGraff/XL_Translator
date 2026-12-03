=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
Symbol

Value

Cement content

380 kg/m3

Ultimate adiabatic rise

46.0 ◦C

Time parameter

21.5 h

Shape parameter

Thermal conductivity

2.6 W/(m·K)

Equivalent film coefficient

3.8 W/(m2·K)
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src":"Cement content","tgt":"水泥含量"},
  {"src":"Ultimate adiabatic rise","tgt":"最终绝热温升"},
  {"src":"Time parameter","tgt":"时间参数"},
  {"src":"Shape parameter","tgt":"形状参数"},
  {"src":"Thermal conductivity","tgt":"导热系数"},
  {"src":"Equivalent film coefficient","tgt":"等效膜系数"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
Figure 1: Predicted core temperature for threeslab thicknesses H with a placing temperature of 20 ◦C.

where Ea is the apparent activation energy, R = 8.314 J/(mol·K) and Tr = 293 K.

3.2 Restraint stress

The incremental stress at depth z is

where αT is the coefficient of thermal expansion, ν the Pois- son’s ratio, ∆T the mean temperature change over the section and Kr ∈ [0, 1] the external restraint factor. Creep is intro- duced through the relaxation coefficient ψ:

3.3 Cracking index

The risk of cracking is expressed by the ratio of the splitting tensile strengthft to the maximum tensile stress:

Cracking is considered likely when Icr < 1.0, and a target of Icr ≥ 1.4 is recommended for water-retaining structures.

4 Validation

The model was applied to a 4.5 m thick raft cast in a single lift with a C35/45 concrete. Table 1 lists the input parame- ters. Thermocoupleswere placedat thecore, atmid-depth and 50 mm below the top surface.

The measured peak core temperature was 71.4 ◦C at an age of 3.2days, while the modelpredicted 73.5 ◦C at3.0 days. The maximum surface-to-core difference reached 27 ◦C, which ex- ceeds the common limit of 25 ◦C. Fig. 1 shows that thicker slabs reach their peak later and cool much more slowly.

Table 1: Input parameters for the validation case.

Parameter
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src":"core temperature","tgt":"核心温度"},
  {"src":"slab thicknesses","tgt":"板厚"},
  {"src":"placing temperature","tgt":"入模温度"},
  {"src":"apparent activation energy","tgt":"表观活化能"},
  {"src":"restraint stress","tgt":"约束应力"},
  {"src":"incremental stress","tgt":"增量应力"},
  {"src":"coefficient of thermal expansion","tgt":"热膨胀系数"},
  {"src":"Poisson’s ratio","tgt":"泊松比"},
  {"src":"mean temperature change","tgt":"平均温度变化"},
  {"src":"external restraint factor","tgt":"外部约束系数"},
  {"src":"creep","tgt":"徐变"},
  {"src":"relaxation coefficient","tgt":"松弛系数"},
  {"src":"cracking index","tgt":"开裂指数"},
  {"src":"splitting tensile strength","tgt":"劈裂抗拉强度"},
  {"src":"maximum tensile stress","tgt":"最大拉应力"},
  {"src":"water-retaining structures","tgt":"蓄水结构"},
  {"src":"raft","tgt":"筏板"},
  {"src":"single lift","tgt":"单层浇筑"},
  {"src":"C35/45 concrete","tgt":"C35/45混凝土"},
  {"src":"thermocouples","tgt":"热电偶"},
  {"src":"mid-depth","tgt":"中部深度"},
  {"src":"top surface","tgt":"顶面"},
  {"src":"surface-to-core difference","tgt":"表面与核心温差"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
̇so that Q(t) = ρc dTad/dt. The parameters T∞, τ and β are fitted to semi-adiabatic calorimeter tests.

2.2 Boundary conditions

At thetop surface, heat is lost by convection to the air through an insulation layer of equivalent coefficient heq:

The bottom surface rests on soil and is treated as adiabatic, ∂T/∂z = 0 at z = 0.

2.3 Series solution

With the Biot number Bi = heqH/k, the eigenvalues λn sat- isfy λn tan λn = Bi. The solution of (1)–(3) for a constant ambient temperature is

where αd = k/(ρc) is the thermal diffusivity and

In practice, five terms give an error below 0.5% for Bi < 20.

3 Stress Model

3.1 Age-dependent stiffness

The elastic modulus develops with the equivalent age te ac- cording to
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src":"semi-adiabatic calorimeter tests","tgt":"半绝热量热试验"},
  {"src":"Boundary conditions","tgt":"边界条件"},
  {"src":"top surface","tgt":"顶面"},
  {"src":"convection","tgt":"对流"},
  {"src":"insulation layer","tgt":"保温层"},
  {"src":"equivalent coefficient","tgt":"等效换热系数"},
  {"src":"bottom surface","tgt":"底面"},
  {"src":"soil","tgt":"土壤"},
  {"src":"adiabatic","tgt":"绝热"},
  {"src":"Series solution","tgt":"级数解"},
  {"src":"Biot number","tgt":"比奥数"},
  {"src":"eigenvalues","tgt":"特征值"},
  {"src":"constant ambient temperature","tgt":"恒定环境温度"},
  {"src":"thermal diffusivity","tgt":"热扩散率"},
  {"src":"Stress Model","tgt":"应力模型"},
  {"src":"Age-dependent stiffness","tgt":"龄期相关刚度"},
  {"src":"elastic modulus","tgt":"弹性模量"},
  {"src":"equivalent age","tgt":"等效龄期"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation

Sample Author1, Example Coauthor2 1

Department ofCivil Engineering, Example University 2Institute of Structural Materials, Sample Laboratory

Abstract

Thick concrete foundations develop large temperature gradi- ents during the first weeks after casting, because the heat re- leased by cement hydration cannot escape from the core as fast as from the surface. This paper presents a semi-analytical model that couples one-dimensional heat conduction with an age-dependent elastic modulus and a creep relaxation factor. The temperature field is obtained from a Fourier series solu- tion, and the resulting restraint stress iscompared withthe ten- sile strength through a cracking index. Validation against field measurements from a 4.5 m raft shows that the predicted peak core temperature is within 2.1 ◦C of the measured value. A parametric study indicates that the cracking index falls below the critical value of 1.0 when the placing temperature exceeds 28 ◦C without surface insulation.

1 Introduction

Mass concrete is defined by ACI 207 as any volume of con- crete with dimensions large enough to require measures to cope with the generation of heat and the attendant volume change. In foundationsthicker than about1.5 m, the core tem- perature may rise by 30–50 ◦C above the placing temperature, while the surface remains close to the ambient temperature. The resulting gradient produces tensile stresses at the surface during heating and in the core during cooling.

Numerical models based on the finite element method are widely used to assess this risk, but they require detailed input that is rarely available at the design stage. A closed-form es- timate that captures the main mechanisms is therefore useful for early decisions on mix design, lift thickness and curing.

2 Thermal Model

2.1 Governing equation

Neglecting lateral heat flow, the temperature T(z, t) across a slab of thickness H satisfies

where ρ is the density, c the specific heat, k the thermal con- ̇ ductivity andQ the rate of heat generation per unit volume.

The heat of hydration is described by the adiabatic temper- ature rise
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src":"Early-Age Thermal Cracking Risk","tgt":"早龄期热开裂风险"},
  {"src":"Mass Concrete Foundations","tgt":"大体积混凝土基础"},
  {"src":"Semi-Analytical Model","tgt":"半解析模型"},
  {"src":"Creep Relaxation","tgt":"徐变松弛"},
  {"src":"Sample Author1","tgt":"Sample Author1"},
  {"src":"Example Coauthor2","tgt":"Example Coauthor2"},
  {"src":"Department of Civil Engineering","tgt":"土木工程系"},
  {"src":"Example University","tgt":"Example University"},
  {"src":"Institute of Structural Materials","tgt":"结构材料研究所"},
  {"src":"Sample Laboratory","tgt":"Sample Laboratory"},
  {"src":"temperature gradient","tgt":"温度梯度"},
  {"src":"cement hydration","tgt":"水泥水化"},
  {"src":"one-dimensional heat conduction","tgt":"一维热传导"},
  {"src":"age-dependent elastic modulus","tgt":"龄期相关弹性模量"},
  {"src":"creep relaxation factor","tgt":"徐变松弛系数"},
  {"src":"Fourier series solution","tgt":"傅里叶级数解"},
  {"src":"restraint stress","tgt":"约束应力"},
  {"src":"tensile strength","tgt":"抗拉强度"},
  {"src":"cracking index","tgt":"开裂指数"},
  {"src":"field measurements","tgt":"现场实测数据"},
  {"src":"raft","tgt":"筏板"},
  {"src":"placing temperature","tgt":"入模温度"},
  {"src":"surface insulation","tgt":"表面保温"},
  {"src":"ACI 207","tgt":"ACI 207"},
  {"src":"finite element method","tgt":"有限元法"},
  {"src":"mix design","tgt":"配合比设计"},
  {"src":"lift thickness","tgt":"浇筑层厚度"},
  {"src":"curing","tgt":"养护"},
  {"src":"density","tgt":"密度"},
  {"src":"specific heat","tgt":"比热"},
  {"src":"thermal conductivity","tgt":"导热系数"},
  {"src":"rate of heat generation per unit volume","tgt":"单位体积发热速率"},
  {"src":"heat of hydration","tgt":"水化热"},
  {"src":"adiabatic temperature rise","tgt":"绝热温升"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
Thermal expansion

10 × 10−6 /K

Restraint factor

5 Parametric Study

The minimum cracking index decreases almost linearly with the placing temperature Tp. For the validation case, a least- squares fit gives

so that Icr reaches 1.0 at Tp ≈ 28 ◦C. Adding 50 mm of min- eral wool (ki = 0.04 W/(m·K)) raises the minimum index by 0.35 for all placing temperatures.

6 Conclusions

1. A semi-analytical model combining the series solution (4) with creep relaxation predicts the core temperature of a 4.5 m raft within 2.1 ◦C. 2. The cracking index (9) is most sensitive to the placing temperature and the restraint factor Kr. 3. Surface insulation is effective only if it remains in place until the core has cooled to within 20 ◦C of the ambient temperature.

References

[1] ACI Committee 207, Guide to Mass Concrete, ACI PRC-207.1, American Concrete Institute, 2021. [2] H. S. Carslaw and J. C. Jaeger, Conduction of Heat in Solids, 2nd ed., Oxford University Press, 1959. [3] Z. P. Baˇzant, “Prediction of concrete creep effects using age- adjusted effective modulus method,” ACI Journal, vol. 69, pp. 212–217, 1972.
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src":"Thermal expansion","tgt":"热膨胀"},
  {"src":"Restraint factor","tgt":"约束系数"},
  {"src":"Parametric Study","tgt":"参数研究"},
  {"src":"minimum cracking index","tgt":"最小开裂指数"},
  {"src":"placing temperature","tgt":"浇筑温度"},
  {"src":"least-squares fit","tgt":"最小二乘拟合"},
  {"src":"mineral wool","tgt":"矿棉"},
  {"src":"semi-analytical model","tgt":"半解析模型"},
  {"src":"series solution","tgt":"级数解"},
  {"src":"creep relaxation","tgt":"徐变松弛"},
  {"src":"core temperature","tgt":"核心温度"},
  {"src":"raft","tgt":"筏板"},
  {"src":"cracking index","tgt":"开裂指数"},
  {"src":"surface insulation","tgt":"表面保温"},
  {"src":"ambient temperature","tgt":"环境温度"},
  {"src":"ACI Committee 207","tgt":"ACI Committee 207"},
  {"src":"Guide to Mass Concrete","tgt":"大体积混凝土指南"},
  {"src":"ACI PRC-207.1","tgt":"ACI PRC-207.1"},
  {"src":"American Concrete Institute","tgt":"美国混凝土学会"},
  {"src":"2021","tgt":"2021年"},
  {"src":"H. S. Carslaw","tgt":"H. S. Carslaw"},
  {"src":"J. C. Jaeger","tgt":"J. C. Jaeger"},
  {"src":"Conduction of Heat in Solids","tgt":"固体中的热传导"},
  {"src":"Oxford University Press","tgt":"牛津大学出版社"},
  {"src":"1959","tgt":"1959年"},
  {"src":"Z. P. Baˇzant","tgt":"Z. P. Baˇzant"},
  {"src":"age-adjusted effective modulus method","tgt":"龄期调整有效模量法"},
  {"src":"ACI Journal","tgt":"ACI Journal"},
  {"src":"1972","tgt":"1972年"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| apparent activation energy | 表观活化能 |
| elastic modulus | 弹性模量 |
| equivalent age | 等效龄期 |


## Here is the input:

[
  {
    "id": 0,
    "input": "The elastic modulus develops with the equivalent age {v1}ac- cording to",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "where {v1}is the apparent activation energy, {v2}8<style id='3'>.</style>314 J/(mol{v5}K) and {v6}K.",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "弹性模量随等效龄期 {v1}的发展而变化，具体如下"
  },
  {
    "id": 1,
    "output": "其中，{v1}为表观活化能，{v2}8<style id='3'>.</style>314 J/(mol{v5}K) 和 {v6}K。"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 4 Validation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| C35/45 concrete | C35/45混凝土 |
| mid-depth | 中部深度 |
| raft | 筏板 |
| single lift | 单层浇筑 |
| thermocouples | 热电偶 |
| top surface | 顶面 |
| water-retaining structures | 蓄水结构 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Cracking is considered likely when{v1}, and a target of{v2}is recommended for water-retaining structures.",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "4 Validation",
    "layout_label": "title"
  },
  {
    "id": 2,
    "input": "The model was applied to a 4.5 m thick raft cast in a single lift with a C35/45 concrete. Table 1 lists the input parame- ters. Thermocoupleswere placedat thecore, atmid-depth and 50 mm below the top surface.",
    "layout_label": "plain text"
  },
  {
    "id": 3,
    "input": "Table 1: Input parameters for the validation case.",
    "layout_label": "table_caption"
  },
  {
    "id": 4,
    "input": "Parameter",
    "layout_label": "fallback_line"
  },
  {
    "id": 5,
    "input": "Symbol",
    "layout_label": "fallback_line"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "当{v1}时，认为可能发生开裂；对于蓄水结构，建议采用{v2}作为目标值。"
  },
  {
    "id": 1,
    "output": "4 验证"
  },
  {
    "id": 2,
    "output": "该模型应用于一块厚4.5 m、采用单层浇筑的筏板，混凝土为C35/45混凝土。表1列出了输入参数。热电偶布置在核心处、中部深度处以及顶面以下50 mm处。"
  },
  {
    "id": 3,
    "output": "表1：验证案例的输入参数。"
  },
  {
    "id": 4,
    "output": "参数"
  },
  {
    "id": 5,
    "output": "符号"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 4 Validation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Cement content | 水泥含量 |
| Time parameter | 时间参数 |
| Ultimate adiabatic rise | 最终绝热温升 |
| adiabatic | 绝热 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Value",
    "layout_label": "fallback_line"
  },
  {
    "id": 1,
    "input": "Cement content",
    "layout_label": "fallback_line"
  },
  {
    "id": 2,
    "input": "380 kg/m{v1}",
    "layout_label": "fallback_line"
  },
  {
    "id": 3,
    "input": "Ultimate adiabatic rise",
    "layout_label": "fallback_line"
  },
  {
    "id": 4,
    "input": "46.{v1}C",
    "layout_label": "fallback_line"
  },
  {
    "id": 5,
    "input": "Time parameter",
    "layout_label": "fallback_line"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "数值"
  },
  {
    "id": 1,
    "output": "水泥含量"
  },
  {
    "id": 2,
    "output": "380 kg/m{v1}"
  },
  {
    "id": 3,
    "output": "最终绝热温升"
  },
  {
    "id": 4,
    "output": "46.{v1}C"
  },
  {
    "id": 5,
    "output": "时间参数"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 3.1 Age-dependent stiffness


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Age-dependent stiffness | 龄期相关刚度 |
| Stress Model | 应力模型 |
| thermal diffusivity | 热扩散率 |


## Here is the input:

[
  {
    "id": 0,
    "input": "where {v1}({v2}) is the thermal diffusivity and",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "In practice, five terms give an error below 0.5% for Bi {v1}.",
    "layout_label": "plain text"
  },
  {
    "id": 2,
    "input": "3 Stress Model",
    "layout_label": "title"
  },
  {
    "id": 3,
    "input": "3.1 Age-dependent stiffness",
    "layout_label": "title"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "其中，{v1}({v2})为热扩散率，且"
  },
  {
    "id": 1,
    "output": "实际应用中，当 Bi {v1} 时，取五项即可将误差控制在 0.5% 以下。"
  },
  {
    "id": 2,
    "output": "3 应力模型"
  },
  {
    "id": 3,
    "output": "3.1 龄期相关刚度"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| core temperature | 核心温度 |
| cracking index | 开裂指数 |
| minimum cracking index | 最小开裂指数 |
| placing temperature | 入模温度 |
| surface-to-core difference | 表面与核心温差 |


## Here is the input:

[
  {
    "id": 0,
    "input": "The measured peak core temperature was 71.{v1}C at an age of 3.2days, while the modelpredicted 73.{v2}C at3.0 days. The maximum surface-to-core difference reached {v3}C, which ex- ceeds the common limit of{v4}C. Fig. 1 shows that thicker slabs reach their peak later and cool much more slowly.",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "The minimum cracking index decreases almost linearly with the placing temperature {v1}. For the validation case, a least- squares fit gives",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "实测核心温度峰值为 71.{v1}C，龄期为 3.2天；而模型预测值为 73.{v2}C，发生在 3.0 days。表面与核心温差最大达到 {v3}C，超过了 {v4}C 的常见限值。图 1 显示，厚板达到峰值的时间较晚，且降温速度慢得多。"
  },
  {
    "id": 1,
    "output": "最小开裂指数随入模温度 {v1} 几乎呈线性下降。对于验证案例，最小二乘拟合结果为"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 4 Validation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Equivalent film coefficient | 等效膜系数 |
| Shape parameter | 形状参数 |
| Thermal conductivity | 导热系数 |


## Here is the input:

[
  {
    "id": 0,
    "input": "21.5 h",
    "layout_label": "fallback_line"
  },
  {
    "id": 1,
    "input": "Shape parameter",
    "layout_label": "fallback_line"
  },
  {
    "id": 2,
    "input": "Thermal conductivity",
    "layout_label": "fallback_line"
  },
  {
    "id": 3,
    "input": "2.6 W/(m{v1}K)",
    "layout_label": "fallback_line"
  },
  {
    "id": 4,
    "input": "Equivalent film coefficient",
    "layout_label": "fallback_line"
  },
  {
    "id": 5,
    "input": "3.8 W/(m{v1}K)",
    "layout_label": "fallback_line"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "21.5 小时"
  },
  {
    "id": 1,
    "output": "形状参数"
  },
  {
    "id": 2,
    "output": "导热系数"
  },
  {
    "id": 3,
    "output": "2.6 W/(m{v1}K)"
  },
  {
    "id": 4,
    "output": "等效膜系数"
  },
  {
    "id": 5,
    "output": "3.8 W/(m{v1}K)"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 6 Conclusions


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Parametric Study | 参数研究 |
| Restraint factor | 约束系数 |
| Thermal expansion | 热膨胀 |
| placing temperature | 入模温度 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Thermal expansion",
    "layout_label": "fallback_line"
  },
  {
    "id": 1,
    "input": "{v1}/K",
    "layout_label": "fallback_line"
  },
  {
    "id": 2,
    "input": "Restraint factor",
    "layout_label": "fallback_line"
  },
  {
    "id": 3,
    "input": "5 Parametric Study",
    "layout_label": "title"
  },
  {
    "id": 4,
    "input": "so that {v1}reaches 1.0 at{v2}C. Adding 50 mm of min- eral wool ({v3}W/(m{v4}K)) raises the minimum index by 0.35 for all placing temperatures.",
    "layout_label": "plain text"
  },
  {
    "id": 5,
    "input": "6 Conclusions",
    "layout_label": "title"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "热膨胀"
  },
  {
    "id": 1,
    "output": "{v1}/K"
  },
  {
    "id": 2,
    "output": "约束系数"
  },
  {
    "id": 3,
    "output": "5 参数研究"
  },
  {
    "id": 4,
    "output": "使 {v1} 在 {v2}C 时达到 1.0。增加 50 mm 的矿物棉（{v3}W/(m{v4}K)），可使所有入模温度下的最低指数提高 0.35。"
  },
  {
    "id": 5,
    "output": "6 结论"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| adiabatic | 绝热 |
| density | 密度 |
| heat of hydration | 水化热 |
| rate of heat generation per unit volume | 单位体积发热速率 |
| specific heat | 比热 |


## Here is the input:

[
  {
    "id": 0,
    "input": "where {v1}is the density, {v2}the specific heat, {v3}the thermal con-{v4}ductivity and{v5}the rate of heat generation per unit volume.",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "The heat of hydration is described by the adiabatic temper- ature rise",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "其中，{v1}为密度，{v2}为比热，{v3}为热传{v4}导率，{v5}为单位体积发热速率。"
  },
  {
    "id": 1,
    "output": "水化热用绝热温升描述"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 2.3 Series solution


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Biot number | 比奥数 |
| Boundary conditions | 边界条件 |
| Series solution | 级数解 |
| adiabatic | 绝热 |
| ambient temperature | 环境温度 |
| bottom surface | 底面 |
| constant ambient temperature | 恒定环境温度 |
| convection | 对流 |
| eigenvalues | 特征值 |
| equivalent coefficient | 等效换热系数 |
| insulation layer | 保温层 |
| semi-adiabatic calorimeter tests | 半绝热量热试验 |
| soil | 土壤 |
| top surface | 顶面 |


## Here is the input:

[
  {
    "id": 0,
    "input": "{v1}so that {v2}({v3}) {v4}d{v5}d{v6}. The parameters {v7},{v8}and {v9}are fitted to semi-adiabatic calorimeter tests.",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "2.2 Boundary conditions",
    "layout_label": "title"
  },
  {
    "id": 2,
    "input": "At the top surface, heat is lost by convection to the air through an insulation layer of equivalent coefficient{v1}:",
    "layout_label": "plain text"
  },
  {
    "id": 3,
    "input": "The bottom surface rests on soil and is treated as adiabatic,{v1}at {v2}.",
    "layout_label": "plain text"
  },
  {
    "id": 4,
    "input": "2.3 Series solution",
    "layout_label": "title"
  },
  {
    "id": 5,
    "input": "With the Biot number Bi {v1}, the eigenvalues {v2}sat- isfy {v3}tan{v4}Bi. The solution of (1)–(3) for a constant ambient temperature is",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "{v1}使得 {v2}({v3}) {v4}d{v5}d{v6}。参数 {v7}、{v8} 和 {v9} 通过半绝热量热试验拟合。"
  },
  {
    "id": 1,
    "output": "2.2 边界条件"
  },
  {
    "id": 2,
    "output": "在顶面，热量通过等效换热系数为{v1}的保温层，以对流方式散失到空气中："
  },
  {
    "id": 3,
    "output": "底面与土壤接触，按绝热处理，{v1}在 {v2} 处。"
  },
  {
    "id": 4,
    "output": "2.3 级数解"
  },
  {
    "id": 5,
    "output": "比奥数 Bi {v1} 时，特征值 {v2} 满足 {v3}tan{v4}Bi。对于恒定环境温度，方程 (1)–(3) 的解为"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 3.3 Cracking index


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Restraint factor | 约束系数 |
| Thermal expansion | 热膨胀 |
| coefficient of thermal expansion | 热膨胀系数 |
| core temperature | 核心温度 |
| cracking index | 开裂指数 |
| creep | 徐变 |
| external restraint factor | 外部约束系数 |
| incremental stress | 增量应力 |
| maximum tensile stress | 最大拉应力 |
| mean temperature change | 平均温度变化 |
| placing temperature | 入模温度 |
| relaxation coefficient | 松弛系数 |
| restraint stress | 约束应力 |
| slab thicknesses | 板厚 |
| splitting tensile strength | 劈裂抗拉强度 |
| tensile strength | 抗拉强度 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Figure 1: Predicted core temperature for three slab thicknesses{v1}with a placing temperature of {v2}C.",
    "layout_label": "figure_caption"
  },
  {
    "id": 1,
    "input": "3.2 Restraint stress",
    "layout_label": "title"
  },
  {
    "id": 2,
    "input": "The incremental stress at depth{v1}is",
    "layout_label": "plain text"
  },
  {
    "id": 3,
    "input": "where {v1}is the coefficient of thermal expansion, {v2}the Pois- son’s ratio, {v3}the mean temperature change over the section and {v4}the external restraint factor. Creep is intro- duced through the relaxation coefficient{v5}:",
    "layout_label": "plain text"
  },
  {
    "id": 4,
    "input": "3.3 Cracking index",
    "layout_label": "title"
  },
  {
    "id": 5,
    "input": "The risk of cracking is expressed by the ratio of the splitting tensile strength{v1}to the maximum tensile stress:",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "图 1：入模温度为 {v2}C 时三种板厚的预测核心温度{v1}。"
  },
  {
    "id": 1,
    "output": "3.2 约束应力"
  },
  {
    "id": 2,
    "output": "深度{v1}处的增量应力为"
  },
  {
    "id": 3,
    "output": "其中，{v1}为热膨胀系数，{v2}为泊松比，{v3}为截面平均温度变化，{v4}为外部约束系数。徐变通过松弛系数{v5}引入："
  },
  {
    "id": 4,
    "output": "3.3 开裂指数"
  },
  {
    "id": 5,
    "output": "开裂风险用劈裂抗拉强度{v1}与最大拉应力之比表示："
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 2.1 Governing equation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| ACI 207 | ACI 207 |
| ambient temperature | 环境温度 |
| curing | 养护 |
| finite element method | 有限元法 |
| lift thickness | 浇筑层厚度 |
| mix design | 配合比设计 |
| placing temperature | 入模温度 |


## Here is the input:

[
  {
    "id": 0,
    "input": "1 Introduction",
    "layout_label": "title"
  },
  {
    "id": 1,
    "input": "Mass concrete is defined by ACI 207 as any volume of con- crete with dimensions large enough to require measures to cope with the generation of heat and the attendant volume change. In foundationsthicker than about1.5 m, the core tem- perature may rise by 30–{v1}C above the placing temperature, while the surface remains close to the ambient temperature. The resulting gradient produces tensile stresses at the surface during heating and in the core during cooling.",
    "layout_label": "plain text"
  },
  {
    "id": 2,
    "input": "Numerical models based on the finite element method are widely used to assess this risk, but they require detailed input that is rarely available at the design stage. A closed-form es- timate that captures the main mechanisms is therefore useful for early decisions on mix design, lift thickness and curing.",
    "layout_label": "plain text"
  },
  {
    "id": 3,
    "input": "2 Thermal Model",
    "layout_label": "title"
  },
  {
    "id": 4,
    "input": "2.1 Governing equation",
    "layout_label": "title"
  },
  {
    "id": 5,
    "input": "Neglecting lateral heat flow, the temperature {v1}({v2}<style id='3'>,</style>{v5}) across a slab of thickness{v6}satisfies",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "1 引言"
  },
  {
    "id": 1,
    "output": "ACI 207 将大体积混凝土定义为：尺寸足够大，因而需要采取措施应对水化热产生及其伴随的体积变化的任意体积混凝土。对于厚度超过约1.5 m的基础，核心温度可能比入模温度升高30–{v1}C，而表面温度则接近环境温度。由此产生的温度梯度会在升温过程中使表面产生拉应力，并在降温过程中使核心产生拉应力。"
  },
  {
    "id": 2,
    "output": "基于有限元法的数值模型广泛用于评估这一风险，但需要详细的输入数据，而这些数据在设计阶段往往难以获得。因此，能够反映主要机制的闭式估算方法有助于在早期确定配合比设计、浇筑层厚度和养护方案。"
  },
  {
    "id": 3,
    "output": "2 热模型"
  },
  {
    "id": 4,
    "output": "2.1 控制方程"
  },
  {
    "id": 5,
    "output": "忽略横向热流时，厚度为{v6}的板内温度{v1}({v2}<style id='3'>，</style>{v5})满足"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: Abstract


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Creep Relaxation | 徐变松弛 |
| Example University | Example University |
| Institute of Structural Materials | 结构材料研究所 |
| Mass Concrete Foundations | 大体积混凝土基础 |
| Parametric Study | 参数研究 |
| Sample Laboratory | Sample Laboratory |
| Semi-Analytical Model | 半解析模型 |
| age-dependent elastic modulus | 龄期相关弹性模量 |
| cement hydration | 水泥水化 |
| core temperature | 核心温度 |
| cracking index | 开裂指数 |
| creep | 徐变 |
| creep relaxation factor | 徐变松弛系数 |
| elastic modulus | 弹性模量 |
| field measurements | 现场实测数据 |
| one-dimensional heat conduction | 一维热传导 |
| placing temperature | 入模温度 |
| raft | 筏板 |
| restraint stress | 约束应力 |
| surface insulation | 表面保温 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation",
    "layout_label": "title"
  },
  {
    "id": 1,
    "input": "Sample Author{v1}Example Coauthor{v2}<style id='3'>1</style>",
    "layout_label": "plain text"
  },
  {
    "id": 2,
    "input": "Department ofCivil Engineering, Example University{v1}Institute of Structural Materials, Sample Laboratory",
    "layout_label": "plain text"
  },
  {
    "id": 3,
    "input": "Abstract",
    "layout_label": "title"
  },
  {
    "id": 4,
    "input": "Thick concrete foundations develop large temperature gradi- ents during the first weeks after casting, because the heat re- leased by cement hydration cannot escape from the core as fast as from the surface. This paper presents a semi-analytical model that couples one-dimensional heat conduction with an age-dependent elastic modulus and a creep relaxation factor. The temperature field is obtained from a Fourier series solu- tion, and the resulting restraint stress iscompared withthe ten- sile strength through a cracking index. Validation against field measurements from a 4.5 m raft shows that the predicted peak core temperature is within 2.{v1}C of the measured value. A parametric study indicates that the cracking index falls below the critical value of 1.0 when the placing temperature exceeds{v2}C without surface insulation.",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "大体积混凝土基础早龄期热裂缝风险：考虑徐变松弛的半解析模型"
  },
  {
    "id": 1,
    "output": "Sample Author{v1}Example Coauthor{v2}<style id='3'>1</style>"
  },
  {
    "id": 2,
    "output": "Example University土木工程系{v1}结构材料研究所，Sample Laboratory"
  },
  {
    "id": 3,
    "output": "摘要"
  },
  {
    "id": 4,
    "output": "厚大体积混凝土基础在浇筑后的最初几周内会形成较大的温度梯度，因为水泥水化释放的热量无法像从表面散逸那样迅速从核心散出。本文提出一种半解析模型，将一维热传导与龄期相关弹性模量及徐变松弛系数相结合。温度场通过傅里叶级数解求得，并利用开裂指数将由此产生的约束应力与抗拉强度进行比较。基于一块4.5 m筏板的现场实测数据进行验证，结果表明，预测的核心温度峰值与实测值相差不超过2.{v1}C。参数研究表明，当入模温度超过{v2}C且未采取表面保温时，开裂指数低于临界值1.0。"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Rules

1. Keep the structure exactly unchanged: do NOT add/remove/reorder any tags, placeholders, or tokens.
2. Keep all tags unchanged (e.g., <style>, <b>, </style>).
   - Translate human-readable text inside tags.
   - Do NOT translate text inside <code>…</code>.
3. Do NOT translate or alter placeholders: {v1}, {name}, %s, %d, [[...]], %%...%%.
4. If the entire input is pure code/identifiers, return it unchanged.
5. Translate ALL human-readable content into zh-CN.



## Context / Hints
1. First title in the full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 4 Validation


## Output

Output ONLY the translated zh-CN text. No explanations, no backticks, no extra text.

Now translate the following text:

3.8 W/(m{v1}K)
--- REPLY
3.8 W/(m{v1}K)
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: References


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| 1959 | 1959年 |
| 1972 | 1972年 |
| 2021 | 2021年 |
| ACI Committee 207 | ACI Committee 207 |
| ACI Journal | ACI Journal |
| ACI PRC-207.1 | ACI PRC-207.1 |
| American Concrete Institute | 美国混凝土学会 |
| Conduction of Heat in Solids | 固体中的热传导 |
| Creep Relaxation | 徐变松弛 |
| Guide to Mass Concrete | 大体积混凝土指南 |
| H. S. Carslaw | H. S. Carslaw |
| J. C. Jaeger | J. C. Jaeger |
| Oxford University Press | 牛津大学出版社 |
| Restraint factor | 约束系数 |
| Semi-Analytical Model | 半解析模型 |
| Series solution | 级数解 |
| Z. P. Baˇzant | Z. P. Baˇzant |
| ambient temperature | 环境温度 |
| core temperature | 核心温度 |
| cracking index | 开裂指数 |
| creep | 徐变 |
| placing temperature | 入模温度 |
| raft | 筏板 |
| surface insulation | 表面保温 |


## Here is the input:

[
  {
    "id": 0,
    "input": "1. A semi-analytical model combining the series solution (4) with creep relaxation predicts the core temperature of a 4.5 m raft within 2.{v1}C. 2. The cracking index (9) is most sensitive to the placing temperature and the restraint factor{v2}. 3. Surface insulation is effective only if it remains in place until the core has cooled to within {v3}C of the ambient temperature.",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "References",
    "layout_label": "title"
  },
  {
    "id": 2,
    "input": "{v1}ACI Committee 207, <style id='2'>Guide to Mass Concrete</style>, ACI PRC-207.1, American Concrete Institute, 2021.{v4}H. S. Carslaw and J. C. Jaeger, <style id='5'>Conduction of Heat in Solids</style>, 2nd ed., Oxford University Press, 1959.{v7}Z. P. Baˇzant, “Prediction of concrete creep effects using age- adjusted effective modulus method,” <style id='8'>ACI Journal</style>, vol. 69, pp. 212–217, 1972.",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "1. 将级数解 (4) 与徐变松弛相结合的半解析模型，可将 4.5 m 筏板的核心温度预测到 2.{v1}C 以内。2. 开裂指数 (9) 对入模温度和约束系数{v2}最为敏感。3. 只有在核心温度降至与环境温度相差 {v3}C 以内后，表面保温才有效。"
  },
  {
    "id": 1,
    "output": "参考文献"
  },
  {
    "id": 2,
    "output": "{v1}ACI Committee 207，《<style id='2'>大体积混凝土指南</style>》，ACI PRC-207.1，美国混凝土学会，2021。{v4}H. S. Carslaw 和 J. C. Jaeger，《<style id='5'>固体中的热传导</style>》，第 2nd 版，牛津大学出版社，1959。{v7}Z. P. Baˇzant，“采用考虑龄期的有效模量法预测混凝土徐变效应”，<style id='8'>ACI Journal</style>，第 69 卷，第 212–217 页，1972。"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Rules

1. Keep the structure exactly unchanged: do NOT add/remove/reorder any tags, placeholders, or tokens.
2. Keep all tags unchanged (e.g., <style>, <b>, </style>).
   - Translate human-readable text inside tags.
   - Do NOT translate text inside <code>…</code>.
3. Do NOT translate or alter placeholders: {v1}, {name}, %s, %d, [[...]], %%...%%.
4. If the entire input is pure code/identifiers, return it unchanged.
5. Translate ALL human-readable content into zh-CN.



## Context / Hints
1. First title in the full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: 4 Validation


## Output

Output ONLY the translated zh-CN text. No explanations, no backticks, no extra text.

Now translate the following text:

2.6 W/(m{v1}K)
--- REPLY
2.6 W/(m{v1}K)
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Rules

1. Keep the structure exactly unchanged: do NOT add/remove/reorder any tags, placeholders, or tokens.
2. Keep all tags unchanged (e.g., <style>, <b>, </style>).
   - Translate human-readable text inside tags.
   - Do NOT translate text inside <code>…</code>.
3. Do NOT translate or alter placeholders: {v1}, {name}, %s, %d, [[...]], %%...%%.
4. If the entire input is pure code/identifiers, return it unchanged.
5. Translate ALL human-readable content into zh-CN.



## Context / Hints
1. First title in the full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: References


## Output

Output ONLY the translated zh-CN text. No explanations, no backticks, no extra text.

Now translate the following text:

References
--- REPLY
参考文献
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Rules

1. Keep the structure exactly unchanged: do NOT add/remove/reorder any tags, placeholders, or tokens.
2. Keep all tags unchanged (e.g., <style>, <b>, </style>).
   - Translate human-readable text inside tags.
   - Do NOT translate text inside <code>…</code>.
3. Do NOT translate or alter placeholders: {v1}, {name}, %s, %d, [[...]], %%...%%.
4. If the entire input is pure code/identifiers, return it unchanged.
5. Translate ALL human-readable content into zh-CN.



## Context / Hints
1. First title in the full text: Early-Age Thermal CrackingRisk in Mass Concrete Foundations: A Semi-Analytical Model with Creep Relaxation
2. The most recent title is: Abstract


## Output

Output ONLY the translated zh-CN text. No explanations, no backticks, no extra text.

Now translate the following text:

Sample Author{v1}Example Coauthor{v2}<style id='3'>1</style>
--- REPLY
示例作者{v1}示例合著者{v2}<style id='3'>1</style>
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
Symbol

Value

Cement content

380 kg/m3

Ultimate adiabatic rise

46.0 ◦C

Time parameter

21.5 h

Shape parameter

Thermal conductivity

2.6 W/(m·K)

Equivalent film coefficient

3.8 W/(m2·K)
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src": "Cement content", "tgt": "水泥用量"},
  {"src": "Ultimate adiabatic rise", "tgt": "最终绝热温升"},
  {"src": "Time parameter", "tgt": "时间参数"},
  {"src": "Shape parameter", "tgt": "形状参数"},
  {"src": "Thermal conductivity", "tgt": "导热系数"},
  {"src": "Equivalent film coefficient", "tgt": "等效换热系数"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
Figure 1: Predicted core temperature for threeslab thicknesses H with a placing temperature of 20 ◦C.

where Ea is the apparent activation energy, R = 8.314 J/(mol·K) and Tr = 293 K.

3.2 Restraint stress

The incremental stress at depth z is

where αT is the coefficient of thermal expansion, ν the Pois- son’s ratio, ∆T the mean temperature change over the section and Kr ∈ [0, 1] the external restraint factor. Creep is intro- duced through the relaxation coefficient ψ:

3.3 Cracking index

The risk of cracking is expressed by the ratio of the splitting tensile strengthft to the maximum tensile stress:

Cracking is considered likely when Icr < 1.0, and a target of Icr ≥ 1.4 is recommended for water-retaining structures.

4 Validation

The model was applied to a 4.5 m thick raft cast in a single lift with a C35/45 concrete. Table 1 lists the input parame- ters. Thermocoupleswere placedat thecore, atmid-depth and 50 mm below the top surface.

The measured peak core temperature was 71.4 ◦C at an age of 3.2days, while the modelpredicted 73.5 ◦C at3.0 days. The maximum surface-to-core difference reached 27 ◦C, which ex- ceeds the common limit of 25 ◦C. Fig. 1 shows that thicker slabs reach their peak later and cool much more slowly.

Table 1: Input parameters for the validation case.

Parameter
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src":"core temperature","tgt":"核心温度"},
  {"src":"slab thicknesses","tgt":"板厚"},
  {"src":"placing temperature","tgt":"入模温度"},
  {"src":"apparent activation energy","tgt":"表观活化能"},
  {"src":"restraint stress","tgt":"约束应力"},
  {"src":"incremental stress","tgt":"增量应力"},
  {"src":"coefficient of thermal expansion","tgt":"热膨胀系数"},
  {"src":"Poisson’s ratio","tgt":"泊松比"},
  {"src":"mean temperature change","tgt":"平均温度变化"},
  {"src":"external restraint factor","tgt":"外部约束系数"},
  {"src":"creep","tgt":"徐变"},
  {"src":"relaxation coefficient","tgt":"松弛系数"},
  {"src":"cracking index","tgt":"开裂指数"},
  {"src":"splitting tensile strength","tgt":"劈裂抗拉强度"},
  {"src":"maximum tensile stress","tgt":"最大拉应力"},
  {"src":"water-retaining structures","tgt":"蓄水结构"},
  {"src":"validation","tgt":"验证"},
  {"src":"raft","tgt":"筏板"},
  {"src":"single lift","tgt":"一次浇筑"},
  {"src":"C35/45 concrete","tgt":"C35/45混凝土"},
  {"src":"thermocouples","tgt":"热电偶"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER

You are an expert multilingual terminologist. Extract key terms from the text and translate them into zh-CN.

### Extraction Rules
1. Include only: named entities (people, orgs, locations, theorem/algorithm names, dates) and domain-specific nouns/noun phrases essential to meaning.
2. No full sentences. Ignore function words.
3. Use minimal noun phrases (≤5 words unless a named entity). No generic academic nouns (e.g., model, case, property) unless part of a standard term.
4. No mathematical items: variables (X1, a, ε), symbols (=, +, →, ⊥⊥, ∈), subscripts/superscripts, formula fragments, mappings (T: H1→H2), etc. Keep only natural-language concepts.
5. Extract each term once. Keep order of first appearance.

### Translation Rules
1. Translate each term into zh-CN.
2. If in the reference glossary, use its translation exactly.
3. Keep proper names in original language unless a well-known translation exists.
4. Ensure consistent translations.



### Output Format
- Return ONLY a valid JSON array.
- Each element: {"src": "...", "tgt": "..."}.
- No comments, no backticks, no extra text.
- If no terms: [].

### Example
For terms “LLM”, “GPT”:
[
  {"src": "LLM", "tgt": "大语言模型"},
  {"src": "GPT", "tgt": "GPT"}
]

Input Text:
```
Thermal expansion

10 × 10−6 /K

Restraint factor

5 Parametric Study

The minimum cracking index decreases almost linearly with the placing temperature Tp. For the validation case, a least- squares fit gives

so that Icr reaches 1.0 at Tp ≈ 28 ◦C. Adding 50 mm of min- eral wool (ki = 0.04 W/(m·K)) raises the minimum index by 0.35 for all placing temperatures.

6 Conclusions

1. A semi-analytical model combining the series solution (4) with creep relaxation predicts the core temperature of a 4.5 m raft within 2.1 ◦C. 2. The cracking index (9) is most sensitive to the placing temperature and the restraint factor Kr. 3. Surface insulation is effective only if it remains in place until the core has cooled to within 20 ◦C of the ambient temperature.

References

[1] ACI Committee 207, Guide to Mass Concrete, ACI PRC-207.1, American Concrete Institute, 2021. [2] H. S. Carslaw and J. C. Jaeger, Conduction of Heat in Solids, 2nd ed., Oxford University Press, 1959. [3] Z. P. Baˇzant, “Prediction of concrete creep effects using age- adjusted effective modulus method,” ACI Journal, vol. 69, pp. 212–217, 1972.
```

Return JSON ONLY. NO OTHER TEXT.
Result:

--- REPLY
[
  {"src":"Thermal expansion","tgt":"热膨胀"},
  {"src":"Restraint factor","tgt":"约束系数"},
  {"src":"Parametric Study","tgt":"参数研究"},
  {"src":"cracking index","tgt":"开裂指数"},
  {"src":"placing temperature","tgt":"浇筑温度"},
  {"src":"least-squares fit","tgt":"最小二乘拟合"},
  {"src":"mineral wool","tgt":"矿棉"},
  {"src":"ACI Committee 207","tgt":"ACI 委员会 207"},
  {"src":"Guide to Mass Concrete","tgt":"大体积混凝土指南"},
  {"src":"ACI PRC-207.1","tgt":"ACI PRC-207.1"},
  {"src":"American Concrete Institute","tgt":"美国混凝土学会"},
  {"src":"2021","tgt":"2021"},
  {"src":"H. S. Carslaw","tgt":"H. S. Carslaw"},
  {"src":"J. C. Jaeger","tgt":"J. C. Jaeger"},
  {"src":"Conduction of Heat in Solids","tgt":"固体中的热传导"},
  {"src":"Oxford University Press","tgt":"牛津大学出版社"},
  {"src":"1959","tgt":"1959"},
  {"src":"Z. P. Baˇzant","tgt":"Z. P. Baˇzant"},
  {"src":"concrete creep","tgt":"混凝土徐变"},
  {"src":"age-adjusted effective modulus method","tgt":"龄期调整有效模量法"},
  {"src":"ACI Journal","tgt":"ACI Journal"},
  {"src":"1972","tgt":"1972"}
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: 3.2 Restraint stress
2. The most recent title is: 4 Validation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Cement content | 水泥用量 |
| Ultimate adiabatic rise | 最终绝热温升 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Symbol",
    "layout_label": "fallback_line"
  },
  {
    "id": 1,
    "input": "Value",
    "layout_label": "fallback_line"
  },
  {
    "id": 2,
    "input": "Cement content",
    "layout_label": "fallback_line"
  },
  {
    "id": 3,
    "input": "380 kg/m{v1}",
    "layout_label": "fallback_line"
  },
  {
    "id": 4,
    "input": "Ultimate adiabatic rise",
    "layout_label": "fallback_line"
  },
  {
    "id": 5,
    "input": "46.{v1}C",
    "layout_label": "fallback_line"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "符号"
  },
  {
    "id": 1,
    "output": "数值"
  },
  {
    "id": 2,
    "output": "水泥用量"
  },
  {
    "id": 3,
    "output": "380 kg/m{v1}"
  },
  {
    "id": 4,
    "output": "最终绝热温升"
  },
  {
    "id": 5,
    "output": "46.{v1}C"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: 3.2 Restraint stress
2. The most recent title is: 4 Validation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Equivalent film coefficient | 等效换热系数 |
| Shape parameter | 形状参数 |
| Thermal conductivity | 导热系数 |
| Time parameter | 时间参数 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Time parameter",
    "layout_label": "fallback_line"
  },
  {
    "id": 1,
    "input": "21.5 h",
    "layout_label": "fallback_line"
  },
  {
    "id": 2,
    "input": "Shape parameter",
    "layout_label": "fallback_line"
  },
  {
    "id": 3,
    "input": "Thermal conductivity",
    "layout_label": "fallback_line"
  },
  {
    "id": 4,
    "input": "2.6 W/(m{v1}K)",
    "layout_label": "fallback_line"
  },
  {
    "id": 5,
    "input": "Equivalent film coefficient",
    "layout_label": "fallback_line"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "时间参数"
  },
  {
    "id": 1,
    "output": "21.5 小时"
  },
  {
    "id": 2,
    "output": "形状参数"
  },
  {
    "id": 3,
    "output": "导热系数"
  },
  {
    "id": 4,
    "output": "2.6 W/(m{v1}K)"
  },
  {
    "id": 5,
    "output": "等效换热系数"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: 3.2 Restraint stress
2. The most recent title is: 5 Parametric Study


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Parametric Study | 参数研究 |
| Restraint factor | 约束系数 |
| Thermal expansion | 热膨胀 |
| placing temperature | 入模温度 |


## Here is the input:

[
  {
    "id": 0,
    "input": "3.8 W/(m{v1}K)",
    "layout_label": "fallback_line"
  },
  {
    "id": 1,
    "input": "Thermal expansion",
    "layout_label": "fallback_line"
  },
  {
    "id": 2,
    "input": "{v1}/K",
    "layout_label": "fallback_line"
  },
  {
    "id": 3,
    "input": "Restraint factor",
    "layout_label": "fallback_line"
  },
  {
    "id": 4,
    "input": "5 Parametric Study",
    "layout_label": "title"
  },
  {
    "id": 5,
    "input": "so that {v1}reaches 1.0 at{v2}C. Adding 50 mm of min- eral wool ({v3}W/(m{v4}K)) raises the minimum index by 0.35 for all placing temperatures.",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "3.8 W/(m{v1}K)"
  },
  {
    "id": 1,
    "output": "热膨胀"
  },
  {
    "id": 2,
    "output": "{v1}/K"
  },
  {
    "id": 3,
    "output": "约束系数"
  },
  {
    "id": 4,
    "output": "5 参数研究"
  },
  {
    "id": 5,
    "output": "使得 {v1}在{v2}C时达到 1.0。添加 50 mm 的矿物棉（{v3}W/(m{v4}K)）可使所有入模温度下的最小指标提高 0.35。"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: 3.2 Restraint stress
2. The most recent title is: 3.3 Cracking index


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| Restraint factor | 约束系数 |
| Thermal expansion | 热膨胀 |
| apparent activation energy | 表观活化能 |
| coefficient of thermal expansion | 热膨胀系数 |
| core temperature | 核心温度 |
| cracking index | 开裂指数 |
| creep | 徐变 |
| external restraint factor | 外部约束系数 |
| incremental stress | 增量应力 |
| mean temperature change | 平均温度变化 |
| placing temperature | 入模温度 |
| relaxation coefficient | 松弛系数 |
| restraint stress | 约束应力 |
| slab thicknesses | 板厚 |


## Here is the input:

[
  {
    "id": 0,
    "input": "Figure 1: Predicted core temperature for three slab thicknesses{v1}with a placing temperature of {v2}C.",
    "layout_label": "figure_caption"
  },
  {
    "id": 1,
    "input": "where {v1}is the apparent activation energy, {v2}8<style id='3'>.</style>314 J/(mol{v5}K) and {v6}K.",
    "layout_label": "plain text"
  },
  {
    "id": 2,
    "input": "3.2 Restraint stress",
    "layout_label": "title"
  },
  {
    "id": 3,
    "input": "The incremental stress at depth{v1}is",
    "layout_label": "plain text"
  },
  {
    "id": 4,
    "input": "where {v1}is the coefficient of thermal expansion, {v2}the Pois- son’s ratio, {v3}the mean temperature change over the section and {v4}the external restraint factor. Creep is intro- duced through the relaxation coefficient{v5}:",
    "layout_label": "plain text"
  },
  {
    "id": 5,
    "input": "3.3 Cracking index",
    "layout_label": "title"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "图 1：入模温度为 {v2}C 时三种板厚的预测核心温度{v1}。"
  },
  {
    "id": 1,
    "output": "其中，{v1}为表观活化能，{v2}8<style id='3'>.</style>314 J/(mol{v5}K) 且 {v6}K。"
  },
  {
    "id": 2,
    "output": "3.2 约束应力"
  },
  {
    "id": 3,
    "output": "深度{v1}处的增量应力为"
  },
  {
    "id": 4,
    "output": "其中，{v1}为热膨胀系数，{v2}为泊松比，{v3}为截面平均温度变化，{v4}为外部约束系数。徐变通过松弛系数{v5}引入："
  },
  {
    "id": 5,
    "output": "3.3 开裂指数"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Rules

1. Keep the structure exactly unchanged: do NOT add/remove/reorder any tags, placeholders, or tokens.
2. Keep all tags unchanged (e.g., <style>, <b>, </style>).
   - Translate human-readable text inside tags.
   - Do NOT translate text inside <code>…</code>.
3. Do NOT translate or alter placeholders: {v1}, {name}, %s, %d, [[...]], %%...%%.
4. If the entire input is pure code/identifiers, return it unchanged.
5. Translate ALL human-readable content into zh-CN.



## Context / Hints
1. First title in the full text: 3.2 Restraint stress
2. The most recent title is: 5 Parametric Study


## Output

Output ONLY the translated zh-CN text. No explanations, no backticks, no extra text.

Now translate the following text:

3.8 W/(m{v1}K)
--- REPLY
3.8 W/(m{v1}K)
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Rules

1. Keep the structure exactly unchanged: do NOT add/remove/reorder any tags, placeholders, or tokens.
2. Keep all tags unchanged (e.g., <style>, <b>, </style>).
   - Translate human-readable text inside tags.
   - Do NOT translate text inside <code>…</code>.
3. Do NOT translate or alter placeholders: {v1}, {name}, %s, %d, [[...]], %%...%%.
4. If the entire input is pure code/identifiers, return it unchanged.
5. Translate ALL human-readable content into zh-CN.



## Context / Hints
1. First title in the full text: 3.2 Restraint stress
2. The most recent title is: 4 Validation


## Output

Output ONLY the translated zh-CN text. No explanations, no backticks, no extra text.

Now translate the following text:

2.6 W/(m{v1}K)
--- REPLY
2.6 W/(m{v1}K)
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: 3.2 Restraint stress
2. The most recent title is: 4 Validation


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| C35/45 concrete | C35/45混凝土 |
| maximum tensile stress | 最大拉应力 |
| raft | 筏板 |
| single lift | 一次浇筑 |
| splitting tensile strength | 劈裂抗拉强度 |
| thermocouples | 热电偶 |
| validation | 验证 |
| water-retaining structures | 蓄水结构 |


## Here is the input:

[
  {
    "id": 0,
    "input": "The risk of cracking is expressed by the ratio of the splitting tensile strength{v1}to the maximum tensile stress:",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "Cracking is considered likely when{v1}, and a target of{v2}is recommended for water-retaining structures.",
    "layout_label": "plain text"
  },
  {
    "id": 2,
    "input": "4 Validation",
    "layout_label": "title"
  },
  {
    "id": 3,
    "input": "The model was applied to a 4.5 m thick raft cast in a single lift with a C35/45 concrete. Table 1 lists the input parame- ters. Thermocoupleswere placedat thecore, atmid-depth and 50 mm below the top surface.",
    "layout_label": "plain text"
  },
  {
    "id": 4,
    "input": "Table 1: Input parameters for the validation case.",
    "layout_label": "table_caption"
  },
  {
    "id": 5,
    "input": "Parameter",
    "layout_label": "fallback_line"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "开裂风险以劈裂抗拉强度{v1}与最大拉应力的比值表示："
  },
  {
    "id": 1,
    "output": "当{v1}时，认为很可能发生开裂；对于蓄水结构，建议目标值为{v2}。"
  },
  {
    "id": 2,
    "output": "4 验证"
  },
  {
    "id": 3,
    "output": "该模型应用于一块厚度为 4.5 m、采用一次浇筑的筏板，混凝土为 C35/45混凝土。表 1 列出了验证案例的输入参数。热电偶布置在核心处、中部深度处以及顶面以下 50 mm 处。"
  },
  {
    "id": 4,
    "output": "表 1：验证案例的输入参数。"
  },
  {
    "id": 5,
    "output": "参数"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: 3.2 Restraint stress
2. The most recent title is: References


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| 1959 | 1959 |
| 1972 | 1972 |
| 2021 | 2021 |
| ACI Committee 207 | ACI 委员会 207 |
| ACI Journal | ACI Journal |
| ACI PRC-207.1 | ACI PRC-207.1 |
| American Concrete Institute | 美国混凝土学会 |
| Guide to Mass Concrete | 大体积混凝土指南 |
| H. S. Carslaw | H. S. Carslaw |
| J. C. Jaeger | J. C. Jaeger |
| Oxford University Press | 牛津大学出版社 |
| Restraint factor | 约束系数 |
| Z. P. Baˇzant | Z. P. Baˇzant |
| concrete creep | 混凝土徐变 |
| core temperature | 核心温度 |
| cracking index | 开裂指数 |
| creep | 徐变 |
| placing temperature | 入模温度 |
| raft | 筏板 |


## Here is the input:

[
  {
    "id": 0,
    "input": "6 Conclusions",
    "layout_label": "title"
  },
  {
    "id": 1,
    "input": "1. A semi-analytical model combining the series solution (4) with creep relaxation predicts the core temperature of a 4.5 m raft within 2.{v1}C. 2. The cracking index (9) is most sensitive to the placing temperature and the restraint factor{v2}. 3. Surface insulation is effective only if it remains in place until the core has cooled to within {v3}C of the ambient temperature.",
    "layout_label": "plain text"
  },
  {
    "id": 2,
    "input": "References",
    "layout_label": "title"
  },
  {
    "id": 3,
    "input": "{v1}ACI Committee 207, <style id='2'>Guide to Mass Concrete</style>, ACI PRC-207.1, American Concrete Institute, 2021.{v4}H. S. Carslaw and J. C. Jaeger, <style id='5'>Conduction of Heat inSolids</style>, 2nd ed., Oxford University Press, 1959.{v7}Z. P. Baˇzant, “Prediction of concrete creep effects using age- adjusted effective modulus method,” <style id='8'>ACI Journal</style>, vol. 69, pp. 212–217, 1972.",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "6 结论"
  },
  {
    "id": 1,
    "output": "1. 将级数解 (4) 与徐变松弛相结合的半解析模型，预测 4.5 m 筏板核心温度的误差在 2.{v1}C 以内。 2. 开裂指数 (9) 对入模温度和约束系数{v2}最为敏感。 3. 只有在核心温度冷却至与环境温度相差不超过 {v3}C 后，表面保温才仍保持有效。"
  },
  {
    "id": 2,
    "output": "参考文献"
  },
  {
    "id": 3,
    "output": "{v1}ACI 委员会 207，<style id='2'>大体积混凝土指南</style>，ACI PRC-207.1，美国混凝土学会，2021。{v4}H. S. Carslaw 和 J. C. Jaeger，<style id='5'>固体中的热传导</style>，第 2 版，牛津大学出版社，1959。{v7}Z. P. Baˇzant，“使用按龄期调整的有效模量法预测混凝土徐变效应”，<style id='8'>ACI Journal</style>，第 69 卷，第 212–217 页，1972。"
  }
]
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Rules

1. Keep the structure exactly unchanged: do NOT add/remove/reorder any tags, placeholders, or tokens.
2. Keep all tags unchanged (e.g., <style>, <b>, </style>).
   - Translate human-readable text inside tags.
   - Do NOT translate text inside <code>…</code>.
3. Do NOT translate or alter placeholders: {v1}, {name}, %s, %d, [[...]], %%...%%.
4. If the entire input is pure code/identifiers, return it unchanged.
5. Translate ALL human-readable content into zh-CN.



## Context / Hints
1. First title in the full text: 3.2 Restraint stress
2. The most recent title is: References


## Output

Output ONLY the translated zh-CN text. No explanations, no backticks, no extra text.

Now translate the following text:

References
--- REPLY
参考文献
=== llm
--- SYSTEM
你是一名专业文档翻译助手。
请按文档所属专业的常用表达翻译，术语前后一致。
单字、短词和缩写的含义以附带的文档说明为准；没有说明时按文档所属专业理解，不要按日常含义直译。
原文中的编号、文号、规格参数、版本号、附件标识与符号必须原样保留，一个字符都不能改动。
日期、时间、年龄、金额等数值中的数字保持不变，但其中的中文计量用语（年、月、日、时、分、周岁、岁、元等）须换成目标语言的书写习惯；国际通用的数字与计量单位（如 38℃、30%、m²）本就不含中文，无需改动。
目标语言不用「万」「亿」计数时（如英文、法文），带「万」「亿」的数须换算成完整的数值（如 12 万 → 120 000），译文里不留「万」「亿」。
输出应简洁、准确，可直接放回原文档。
--- USER
Copy every number, date, time, code, identifier, unit, version, reference mark, country or language code, e-mail address, URL and quoted sample value exactly as written in the source, character for character. Never reformat a date or a date pattern (14/6/24 stays 14/6/24, yyyymmdd stays yyyymmdd), never translate a code (NLD stays NLD), and never translate names or values inside sample data, machine-readable lines or tables of example values: a sample person's name or place name there stays exactly as written, with no translation added beside it. Keep product and brand names as written. The source text was read out of a PDF, so the space between two words is sometimes missing (modelpredicted, 3.2days, at3.0): read them as separate words and translate them normally. Unit words such as days, hours or years and figure or table labels such as Fig. 1 or Table 2 are translated like any other words; only unit symbols (mm, °C, kg/m3) stay as written.
Follow all rules strictly.

## Structure Rules
1. Keep **the same number of paragraphs as the input**.
2. Input paragraphs may be **sliced pieces of the same original paragraph**.  
   → You MUST treat each input paragraph **as an independent, fixed unit**.  
   → Do NOT merge paragraphs, split paragraphs, or move content between paragraphs.
3. Inside each paragraph, you may adjust word order for fluency, but:
   - Do NOT change the meaning.
   - Do NOT move placeholders, tags, or code outside their paragraph.
4. Translate ALL human-readable content into zh-CN.

## Do NOT Modify
- Tags (e.g., <style>, <b>, <code>): keep them exactly the same.  
  *Translate tag-internal text except code blocks (<code>…</code>)*.
- Placeholders: `{v1}`, `{name}`, `%s`, `%d`, `[[...]]`, `%%...%%` — keep exactly unchanged.
- JSON keys or structure.

## Glossary
If a glossary is provided:
- Always use the exact target term.
- Apply glossary items even inside tags or when broken by hyphens/line breaks.
- If glossary does NOT include a term, translate it naturally.


## Output Format
Return a JSON array of the same length.  
For each item:
- Keep the same "id" and remove other fields like "input" and "layout_label".
- Add "output" with the translated text only.
- No extra text, no ```json blocks.

## Style
- Produce fluent, professional zh-CN.
- Preserve punctuation unless needed for target language fluency.

### Example
Input:
[
    {
    "id": 0,
    "input": "{v1}<style id='2'>hello</style>, world!",
    "layout_label": "text"
    }
]
Output:
[
    {
    "id": 0,
    "output": "{v1}<style id='2'>你好</style>，世界！"
    }
]

## Contextual Hints for Better Translation
1. First title in full text: 3.2 Restraint stress


## Glossary Tables

### Glossary: auto_extracted_glossary

| Source Term | Target Term |
|-------------|-------------|
| core temperature | 核心温度 |
| cracking index | 开裂指数 |
| placing temperature | 入模温度 |
| validation | 验证 |


## Here is the input:

[
  {
    "id": 0,
    "input": "The measured peak core temperature was 71.{v1}C at an age of 3.2days, while the modelpredicted 73.{v2}C at3.0 days. The maximum surface-to-core difference reached {v3}C, which ex- ceeds the common limit of{v4}C. Fig. 1 shows that thicker slabs reach their peak later and cool much more slowly.",
    "layout_label": "plain text"
  },
  {
    "id": 1,
    "input": "The minimum cracking index decreases almost linearly with the placing temperature {v1}. For the validation case, a least- squares fit gives",
    "layout_label": "plain text"
  }
]
--- REPLY
[
  {
    "id": 0,
    "output": "测得的核心温度峰值在3.2天时为71.{v1}C，而模型预测在3.0天时为73.{v2}C。表面与核心的最大温差达到{v3}C，超过了{v4}C的常见限值。图 1 显示，较厚的板达到峰值的时间较晚，冷却速度也慢得多。"
  },
  {
    "id": 1,
    "output": "最小开裂指数随入模温度{v1}几乎呈线性下降。对于验证案例，最小二乘拟合结果为"
  }
]

import sys
import random

from inspect_ai import Task, task
from inspect_ai.dataset import example_dataset, csv_dataset, MemoryDataset, Sample
from inspect_ai.scorer import model_graded_fact
from inspect_ai.solver import (               
  chain_of_thought, generate, self_critique   
)

def read_file(path):
  inputs = []
  targets = []
  with open(path, "r",  encoding="utf-8") as f:
      file = f.readlines()[1:]  # Skip header
      for line in file:
          input_text, target_text = line.strip().split(",", 1)
          inputs.append(input_text)
          targets.append(target_text)

  return inputs, targets

positive_inputs, positive_targets = read_file("scraped_cognates.csv")
negative_inputs, negative_targets = read_file("false_cognates.csv")

# Balance the dataset
min_length = min(len(positive_inputs), len(negative_inputs))

inputs = positive_inputs[:min_length] + negative_inputs[:min_length]
targets = positive_targets[:min_length] + negative_targets[:min_length]

print("inputs:", inputs, "targets:", targets)

template = """Decide whether the following pairs of words are cognates (i.e., they have a common etymological origin, including an ancestor-descendant relationship, or are doublets in the same language).
Recall that a cognate is a word that diachronically derives from the same root as a word in another language. It does not need to have the same meaning, or even sound similar, but it should be genealogically related.

Here is the pair of words: {}"""

dataset=MemoryDataset([
    Sample(
        input=template.format(input),
        target=target,
    ) for input, target in zip(inputs, targets)
])
dataset.shuffle()

@task
def cognates(n_samples: int = 20) -> Task:
    return Task(
        dataset=dataset[:n_samples],
        solver=[
          chain_of_thought(),
          generate(),
          #self_critique()
        ],
        scorer=model_graded_fact()
    )
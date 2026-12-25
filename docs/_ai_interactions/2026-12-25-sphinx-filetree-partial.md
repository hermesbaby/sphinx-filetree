# sphinx-filetree — partial interaction archive

Date: 2026-12-25. Partial verbatim archive of the available user messages, in chronological order. Full assistant transcript and original tool messages were not available as a lossless export; gaps between these turns are intentional. The canonical documentation summarizes technical discussion and preserves original experiment artifacts. The following entries are not a reconstructed conversation.

## User 1

I'd like to create a Sphinx extension which makes Sphinx create the document tree from the filetree disregard any toctree directives.

## User 2

I like your suggestions and decisions. Let's go with them.

Let's investigate the options a toctree directive offers and see if we need to support it as well or not!

## User 3

Which will be the differences between a document written without and one with our extension? Which flexibility the author can use is taken?

## User 4

Could we handle 3.2 with a wrapper markdown which uses an include statement? So solve it on file-system? (I don't want to use hard- /soft-links because I think they make trouble when working on both Linux and Windows).

## User 5

Can a Sphinx extension contribute or even modify the exclude_patterns list?

## User 6

Could I use the append() function of lists?

## User 7

I like the idea to handle files and also folders beginning with an underscore as excluded. Contents can be still regarded via directives like include, figure, etc.

## User 8

How can our extension deactivate / override the toctree directive?

## User 9

In Sphinx, the internal data structure which is built up from toctree directives is called "document-tree", is this right? Or is it the other one? I remember that there were two ...

## User 10

I have somehow the feeling that our extension can derive one tree from the other?

## User 11

Let's consolidate user guide and software design before we tackle the implementation!

## User 12

Please perform the technical feasibility experiment of the first topic.

## User 13

Install TinyTex and retry the pdf generation!

## User 14

Let's create a spike to verify the assumptions of the topic with the underscore exclusions!

## User 15

I think we are all set for implementation, right?

## User 16

Section numbering: What about using the yaml frontmatter for controlling it
orphan metadata: yaml-frontmatter !?
Virtual index titles: Yes! In addition capitalize
Missing root document: Yes.
Empty directories: Yes!
Conflicting index files: Yes.
Parallel builds: We do need to support it from the beginning on!

## User 17

I just prepared https://github.com/basejumpa/sphinx-filetree  . Apply the notebook sync skill to this chat. Modify it a little so leave out the notebook folder below docs/ because the entire repository is dedicated to the user-guide, software requirements and design, everything under docs/ and then later the implementation ( src/, tests/ ).

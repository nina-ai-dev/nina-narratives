# Communication bridge options

The communication plugin provides a WhatsApp binding. The bridge decision will determine which parts of sending and receiving messages the ontology sees. Volume II keeps private exchanges inside their channel and treats group invitations, suggestions and commitments separately. [Volume II setting](../notes/volume-02-setting.md)

| Option | Ontology input and output | Design question |
|---|---|---|
| Receive and route | The adapter supplies the verified sender, conversation and audience in the frame. The bridge reports addressed and overheard messages as distinct inputs. | Define how Nina learns that she is addressed, including in groups, and what she may retain. |
| Send only on a person's request | A tell offer uses an explicit recipient, channel and content. The bridge distinguishes a sent acknowledgement from a receipt tied to that message. | Define who may send under which account, how an intended audience is verified and whether a second confirmation is needed. |
| Offer messages for review | Nina may draft a suggestion. The person's approval binds that exact draft, recipient and channel before dispatch. | Define how approval expires and what changes require a fresh approval. |

For any send option, controls should cover a mismatched audience, a duplicate or late receipt, and an unavailable channel. A proposal that goes unanswered stays a proposal. Select the bridge scope and its authority model before adding a communication domain or binding a tell deed.

## Decided (the maintainer, 2026-12-11)

Sending is a `tell` deed through the trust model ([SECURITY.md](SECURITY.md)), as any other: the host's `chat_send`
is judged as `tell(group)` or `tell(person)`, and the confirmation protocol holds it. A person's own request for
it is the yes; her own idea, or a later step of a task, is asked (the exact message and recipient on every
screen), and a yes binds that exact message, once, for two minutes. Audience: "to everybody" is one of her chosen
groups; "to a person" is a known person, somebody who wrote to her number in their own chat or somebody of a
group of hers (a phone book later). Nobody else. Receipts are not read yet: "sent" means the channel took it.

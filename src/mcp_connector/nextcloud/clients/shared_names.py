"""How a collection shared into the account is named: one rule for three families.

Nextcloud names an address book, a calendar or a task list that another account shared
into this one "<name> (<owner display name>)", and its URI carries the account id of the
owner after ``_shared_by_``. Neither the owner nor the account id belongs in an answer, a
message or a hint (D-36.1-01). Contacts, calendars and tasks name such a collection with
this one function, so the three families cannot drift apart (D-36.1-02); only the neutral
word differs per family.

Why the owner display name and not a rule over parentheses: the owner picks the display
name freely. An owner called "x) (y" turns a book "Team" into "Team (x) (y)", which looks
exactly like a book "Team (x)" of an owner "y"; no counting of parentheses can tell the two
apart (T-36-F-07, second audit of phase 36). The discovery of every family asks for
``{http://nextcloud.com/ns}owner-displayname``, the name Nextcloud appends, so exactly
" (<that name>)" is cut from the end (ENTSCHEID t-36-f-07=b). Without that property, with a
different one, or with nothing left in front of it, the collection gets the neutral word of
its family. Task lists have read the property this way since D-32-14.
"""

from lxml import etree

from ... import ids

#: The part of the URI of a shared collection in front of the account id of its owner.
SHARED_MARKER: str = ids.SHARED_BY_MARKER

#: The namespace of ``owner-displayname`` on Nextcloud.
NS_NEXTCLOUD_COM = "http://nextcloud.com/ns"

#: The property with the display name of the owner of a collection.
OWNER_DISPLAY_PROP = f"{{{NS_NEXTCLOUD_COM}}}owner-displayname"

#: The neutral words per family, for a shared collection whose name cannot be cut safely.
SHARED_ADDRESS_BOOK = "a shared address book"
SHARED_CALENDAR = "a shared calendar"
SHARED_TASK_LIST = "a shared task list"


def owner_display_of(element: etree._Element | None) -> str:
    """The text of an ``owner-displayname`` element, stripped; empty when there is none."""
    if element is None:
        return ""
    return (element.text or "").strip()


def public_name(
    display_name: str, *, shared: bool, neutral: str, owner_display: str | None = None
) -> str:
    """The name of a collection for answers and messages, without the owner of a share.

    * A name that carries the share marker is the URI fallback of a collection without a
      display name; it is ``neutral``, on own collections too.
    * An own collection keeps its name as it is.
    * A shared collection loses exactly " (<owner_display>)" at its end when the discovery
      delivered ``owner_display`` and something is left in front of it.
    * Everything else is ``neutral``. There is no other fallback.
    """
    if SHARED_MARKER in display_name:
        return neutral
    if not shared:
        return display_name
    owner = (owner_display or "").strip()
    if owner:
        suffix = f" ({owner})"
        if display_name.endswith(suffix):
            head = display_name[: -len(suffix)].strip()
            if head:
                return head
    return neutral

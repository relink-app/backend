from enum import Enum

from channels.generic.websocket import AsyncJsonWebsocketConsumer


class NotificationType(str, Enum):
    FETCH_DONE = "fetch_done"
    DETECT_ALREADY_LINKED_PRS_DONE = "detect_already_linked_prs_done"
    DETECT_POSSIBLE_LINKS = "detect_possible_links"


def get_notification_group_name(user_id):
    return "notification_%s" % user_id


def get_notification_payload(notification_type: NotificationType, data=None):
    return {
        "type": "send_notification",
        "notification_type": notification_type,
        "data": data,
    }


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]

        if self.user.is_anonymous:
            await self.close()

        self.group_name = get_notification_group_name(self.user.id)

        await self.channel_layer.group_add(self.group_name, self.channel_name)

        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def send_notification(self, payload):
        await self.send_json(payload)

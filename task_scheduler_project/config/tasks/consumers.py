import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser


class TaskConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.user = self.scope.get('user')

        if not self.user or isinstance(self.user, AnonymousUser):
            await self.close()
            return

        self.group_name = f'tasks_{self.user.id}'

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name,
        )
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name,
            )

    async def receive(self, text_data):
        pass

    async def task_update(self, event):
        await self.send(text_data=json.dumps({
            'type':    'task_update',
            'payload': event['payload'],
        }))

    async def task_created(self, event):
        await self.send(text_data=json.dumps({
            'type':    'task_created',
            'payload': event['payload'],
        }))

    async def task_deleted(self, event):
        await self.send(text_data=json.dumps({
            'type':    'task_deleted',
            'payload': event['payload'],
        }))
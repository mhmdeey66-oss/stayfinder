from django.test import TestCase
from django.contrib.auth.models import User
from .models import Message

class ChatModelTest(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='user1', password='password')
        self.user2 = User.objects.create_user(username='user2', password='password')

    def test_message_creation(self):
        message = Message.objects.create(
            sender=self.user1,
            receiver=self.user2,
            content='Hello user2'
        )
        self.assertEqual(message.content, 'Hello user2')
        self.assertEqual(message.sender, self.user1)
        self.assertEqual(message.receiver, self.user2)
        self.assertFalse(message.is_read)

    def test_message_ordering(self):
        Message.objects.create(sender=self.user1, receiver=self.user2, content='First')
        Message.objects.create(sender=self.user1, receiver=self.user2, content='Second')
        
        messages = Message.objects.all()
        self.assertEqual(messages[0].content, 'First')
        self.assertEqual(messages[1].content, 'Second')

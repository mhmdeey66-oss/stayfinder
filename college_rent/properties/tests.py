from django.test import TestCase
from django.contrib.auth.models import User
from colleges.models import College
from .models import Property, PropertyReport

class PropertyReportTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='reporter', password='password')
        self.college = College.objects.create(name='Test College', city='City', latitude=0, longitude=0)
        self.property = Property.objects.create(
            title='Test Property',
            owner=self.user,
            college=self.college,
            rent=1000,
            deposit=1000,
            latitude=0,
            longitude=0
        )

    def test_report_creation_and_review(self):
        report = PropertyReport.objects.create(
            reporter=self.user,
            property=self.property,
            reason='FRAUD',
            description='This is a fake property'
        )
        self.assertEqual(report.is_reviewed, False)
        self.assertIsNone(report.admin_remark)
        
        # Test Review
        report.admin_remark = 'Verified fraud'
        report.admin_feedback = 'Action taken'
        report.is_reviewed = True
        report.save()
        
        self.assertEqual(report.is_reviewed, True)
        self.assertEqual(report.admin_remark, 'Verified fraud')
        self.assertEqual(report.admin_feedback, 'Action taken')

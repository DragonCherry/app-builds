import unittest
from render import render

def card(b):
    return f'  <section class="card" id="{b}" data-app="{b}"><h2>Name</h2>    <div class="row"><a aria-label="iOS 설치" href="fixed"><svg></svg> 설치</a></div>  </section>\n'

PAGE = '<title>테스트 빌드</title></style></head><h1>테스트 빌드</h1>'+card('a')+card('b')+card('c')


class PageTest(unittest.TestCase):
    def test_changes(self):
        result = render(PAGE, dict(order=['b'], names={'a':'A&B'}, notes={'b':'hello'}, install='받기',
                                  title='빌드', notice='안내', accent='#123abc'), True)
        self.assertLess(result.index('id="b"'),result.index('id="a"'))
        for item in ('A&amp;B','hello','iOS 받기','빌드','안내','#123abc','id="c"'):
            self.assertIn(item,result)
        self.assertEqual(result.count('href="fixed"'),3)

    def test_guard(self):
        for patch in [dict(command='x'),dict(order=['a','a']),dict(order=['other']),dict(title='<script>'),
                      dict(accent='url(x)'),dict(names={'c':'https://bad'}),dict(notes={'b':'x'*101})]:
            with self.assertRaises(ValueError):
                render(PAGE,patch,True)

    def test_default(self):
        self.assertEqual(render(PAGE,{}).replace('<meta name="page-editor" content="1">\n',''),PAGE)

    def test_retired(self):
        self.assertIn('id="c"',render(PAGE,dict(order=['retired'])))

if __name__ == '__main__':
    unittest.main()

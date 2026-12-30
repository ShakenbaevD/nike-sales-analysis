"""Create an editable Power BI project with embedded, portable Power Query tables."""
import base64
import json
import zlib
from pathlib import Path
from analysis import orders, ROOT

OUT = ROOT / 'powerbi'
REPORT = OUT/'Sales.Report'
MODEL = OUT/'Sales.SemanticModel'
DEF = REPORT/'definition'
URL = 'https://developer.microsoft.com/json-schemas/fabric/item/report/'


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')


def schema(kind, version):
    return {'$schema': URL+'definition/'+kind+'/'+version+'/schema.json'}


def table(name, fields, rows):
    # Json.Document reads the same numeric values regardless of machine locale.
    blob = json.dumps(rows, ensure_ascii=False, separators=(',',':')).encode('utf8')
    payload = base64.b64encode(zlib.compress(blob, 9)[2:-4]).decode('ascii')
    cols = [{'name':k,'dataType':v,'sourceColumn':k,'summarizeBy':'none'} for k,v in fields.items()]
    types = {'string':'type text','int64':'Int64.Type','double':'type number'}
    cast = ', '.join('{"'+k+'", '+types[v]+'}' for k,v in fields.items())
    m = ['let', '    Packed = "'+payload+'",',
         '    Rows = Json.Document(Binary.Decompress(Binary.FromText(Packed, BinaryEncoding.Base64), Compression.Deflate)),',
         '    Data = Table.FromRows(Rows, {'+', '.join('"'+k+'"' for k in fields)+'}),',
         '    Typed = Table.TransformColumnTypes(Data, {'+cast+'}, "en-US")','in','    Typed']
    return {'name':name,'columns':cols,'partitions':[{'name':name,'mode':'import','source':{'type':'m','expression':m}}]}


def measure(name, expr, fmt='#,0'):
    return dict(name=name,expression=expr,formatString=fmt)


def dataset(base):
    names = sorted({(x['product'],x['line']) for x in base})
    cities = sorted({x['city'] for x in base})
    dates = sorted({x['date'] for x in base})
    assert len(names) == len({x[0] for x in names})
    facts = [[int(x['order_id']),x['date'],x['product'],x['city'],x['channel'],x['size'],x['units'],
              x['price'],x['discount'],x['revenue'],x['profit'],1-x['missing_discount'],int(x['complete']),
              int(x['flag']),x['repeated_id']] for x in base]
    sales = table('Sales',{'Order ID':'int64','Day':'string','Product':'string','City':'string',
        'Channel':'string','Size':'string','Units':'int64','Unit price':'double','Discount':'double',
        'Estimated revenue':'double','Reported profit':'double','Known':'int64','Complete':'int64',
        'Review':'int64','Conflict':'int64'}, facts)
    money = '"₹"#,0.00;-"₹"#,0.00;"₹"0.00'
    pct = '0.00%'
    sales['measures'] = [
        measure('Orders','COUNTROWS(Sales)'),
        measure('Revenue','SUM(Sales[Estimated revenue])',money),
        measure('Profit','SUM(Sales[Reported profit])',money),
        measure('Margin','DIVIDE([Profit], [Revenue])',pct),
        measure('Profit per order','DIVIDE([Profit], [Orders])',money),
        measure('Discount recorded','SUM(Sales[Known])'),
        measure('Discount coverage','DIVIDE([Discount recorded], [Orders])',pct),
        measure('Complete orders','SUM(Sales[Complete])'),
        measure('Complete share','DIVIDE([Complete orders], [Orders])',pct),
        measure('Above revenue','SUM(Sales[Review])'),
        measure('Conflicting IDs','SUM(Sales[Conflict])'),
        measure('Missing discounts','[Orders] - [Discount recorded]'),
        measure('Loss orders','COUNTROWS(FILTER(Sales, Sales[Reported profit] < 0))'),
        measure('Observed discount','AVERAGEX(FILTER(Sales, Sales[Known] = 1), Sales[Discount])',pct),
        measure('Recorded discount r',"""VAR Pairs = FILTER(Sales, Sales[Known] = 1)
VAR XMean = AVERAGEX(Pairs, Sales[Discount])
VAR YMean = AVERAGEX(Pairs, Sales[Reported profit])
VAR Numerator = SUMX(Pairs, (Sales[Discount] - XMean) * (Sales[Reported profit] - YMean))
VAR XX = SUMX(Pairs, (Sales[Discount] - XMean)^2)
VAR YY = SUMX(Pairs, (Sales[Reported profit] - YMean)^2)
RETURN IF(COUNTROWS(Pairs) >= 3 && XX > 1E-12 && YY > 1E-12, DIVIDE(Numerator, SQRT(XX * YY)))""",'0.000')]
    tables = [sales,table('Products',{'Product':'string','Line':'string'},names),
              table('Regions',{'City':'string'},[[x] for x in cities]),
              table('Dates',{'Day':'string','Month':'string','Year':'string'},[[x,x[:7],x[:4]] for x in dates])]
    rels = [dict(name='Sales_'+dim, fromTable='Sales',fromColumn=k,toTable=dim,toColumn=k,
                 fromCardinality='many',toCardinality='one',crossFilteringBehavior='oneDirection')
            for dim,k in [('Products','Product'),('Regions','City'),('Dates','Day')]]
    model = {'culture':'en-US','sourceQueryCulture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3',
             'tables':tables,'relationships':rels,'discourageImplicitMeasures':True}
    save(MODEL/'definition.pbism',{'version':'1.0','settings':{}})
    save(MODEL/'model.bim',{'name':'Sales','compatibilityLevel':1600,'model':model})


def literal(v):
    return {'expr':{'Literal':{'Value':v}}}


def prop(v):
    return [{'properties':v}]


def projection(key):
    entity, field = key.split('.') if '.' in key else ('Sales',key)
    obj = 'Column' if '.' in key else 'Measure'
    return {'field':{obj:{'Expression':{'SourceRef':{'Entity':entity}},'Property':field}},
            'queryRef':entity+'.'+field,'nativeQueryRef':field}


def visual(folder, num, kind, title, roles, x,y,w,h, sort=None):
    name = f'{num:020x}'
    state = {role:{'projections':[projection(p) for p in items]} for role,items in roles.items()}
    query = {'queryState':state}
    if sort:
        query['sortDefinition']={'sort':[{'field':projection(sort)['field'],
            'direction':'Ascending' if sort=='Dates.Month' else 'Descending'}]}
    styles = {'title':prop({'show':literal('true'),'text':literal("'"+title+"'"),
                           'fontColor':{'solid':{'color':literal("'#163B33'")}},
                           'fontSize':literal('13D'),'bold':literal('true')}),
              'background':prop({'show':literal('true'),'transparency':literal('0D')}),
              'border':prop({'show':literal('true'),'radius':literal('9D'),
                             'color':{'solid':{'color':literal("'#CEDDD7'")}}})}
    v = {'visualType':kind,'query':query,'visualContainerObjects':styles}
    if kind=='slicer':
        v['objects']={'data':prop({'mode':literal("'Dropdown'")}),
                      'header':prop({'show':literal('false')})}
    if kind=='card':
        v['objects']={'categoryLabels':prop({'show':literal('false')}),
                      'labels':prop({'fontSize':literal('25D'),'labelDisplayUnits':literal('1D')})}
    save(folder/'visuals'/name/'visual.json',{**schema('visualContainer','2.1.0'),'name':name,
         'position':dict(x=x,y=y,width=w,height=h,z=num,tabOrder=num),'visual':v})

def report():
    save(OUT/'Sales.pbip',{'version':'1.0','artifacts':[{'report':{'path':'Sales.Report'}}],
                           'settings':{'enableAutoRecovery':True}})
    save(REPORT/'definition.pbir',{'$schema':URL+'definitionProperties/2.0.0/schema.json',
                                   'version':'4.0','datasetReference':{'byPath':{'path':'../Sales.SemanticModel'}}})
    save(DEF/'version.json',{**schema('versionMetadata','1.0.0'),'version':'2.0.0'})
    theme = {'name':'Retail','dataColors':['#128470','#193A34','#E5904C','#9BCD65','#536EB5'],
             'background':'#FFFFFF','foreground':'#173A33','tableAccent':'#128470',
             'good':'#167963','bad':'#BF512E','neutral':'#C58D20'}
    save(REPORT/'StaticResources/RegisteredResources/Retail.json',theme)
    save(DEF/'report.json',{**schema('report','2.1.0'),
        'themeCollection':{'customTheme':{'name':'Retail.json','reportVersionAtImport':'5.55','type':'RegisteredResources'}},
        'resourcePackages':[{'name':'RegisteredResources','type':'RegisteredResources','items':[
            {'name':'Retail.json','path':'Retail.json','type':'CustomTheme'}]}]})
    pages = [
        ('01   Sales overview', ['Revenue','Profit','Margin','Orders'],
         [('lineChart','Monthly revenue · partial Jul 2023 and Jul 2025','Dates.Month','Revenue'),
          ('clusteredBarChart','Profit by line','Products.Line','Profit'),
          ('clusteredBarChart','Profit by city','Regions.City','Profit'),
          ('clusteredBarChart','Profit per order by line','Products.Line','Profit per order')]),
        ('02   Profitability', ['Profit','Profit per order','Loss orders','Orders'],
         [('clusteredBarChart','Product profit · scroll to compare','Products.Product','Profit'),
          ('clusteredBarChart','Margin by line · uses estimated revenue','Products.Line','Margin'),
          ('lineChart','Profit per order by month','Dates.Month','Profit per order'),
          ('clusteredBarChart','Loss orders by line','Products.Line','Loss orders')]),
        ('03   Discount evidence', ['Discount recorded','Missing discounts','Complete orders','Above revenue'],
         [('clusteredBarChart','Recorded discount vs profit · Pearson r by line','Products.Line','Recorded discount r'),
          ('clusteredBarChart','Discount coverage by line','Products.Line','Discount coverage'),
          ('lineChart','Share with units, price and discount recorded','Dates.Month','Complete share'),
          ('clusteredBarChart','Orders with profit above revenue','Products.Line','Above revenue')])]
    names = []
    for i,(title, cards, charts) in enumerate(pages,1):
        name = f'{i:020x}'
        names.append(name)
        folder = DEF/'pages'/name
        save(folder/'page.json',{**schema('page','2.0.0'),'name':name,'displayName':title,
             'displayOption':'FitToPage','width':1280,'height':760,
             'objects':{'background':prop({'color':{'solid':{'color':literal("'#EFF3F1'")}},
                                          'transparency':literal('0D')})}})
        for j,col in enumerate(['Dates.Year','Regions.City','Sales.Channel','Products.Line']):
            visual(folder,100*i+j,'slicer',col.split('.')[1],{'Values':[col]},16+316*j,12,300,82)
            visual(folder,100*i+4+j,'card',cards[j],{'Values':[cards[j]]},16+316*j,105,300,100)
        for j,(kind,caption,cat,key) in enumerate(charts):
            visual(folder,100*i+8+j,kind,caption,{'Category':[cat],'Y':[key]},16+632*(j%2),
                   218+270*(j//2),616,255,cat if cat=='Dates.Month' else key)
    save(DEF/'pages/pages.json',{**schema('pagesMetadata','1.0.0'),'pageOrder':names,'activePageName':names[0]})


if __name__ == '__main__':
    dataset([x for x in orders() if x['included']])
    report()
